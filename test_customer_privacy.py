
import tempfile,unittest
from contextlib import closing
from pathlib import Path
from forge_customer import register,login,account_data,close_account
from forge_commerce import submit,transition,orders

class PrivacyTests(unittest.TestCase):
    def test_account_data_and_closure(self):
        config={"currency":"PHP","variants":[{"sku":"item","item":"Item","label":"Standard","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            a=register(db,"buyer-a","long-password-123")
            b=register(db,"buyer-b","long-password-456")
            fields={"name":"Buyer","email":"same@example.invalid","qty-item":"1"}
            first=submit(db,config,fields,a)
            second=submit(db,config,fields,b)
            guest=submit(db,config,fields)
            data=account_data(db,a)
            self.assertEqual([r["id"] for r in data["orders"]],[first["id"]])
            self.assertNotIn("password_hash",data)
            with self.assertRaises(ValueError):
                close_account(db,a,"long-password-123")
            transition(db,config,first["id"],"cancelled")
            with self.assertRaises(PermissionError):
                close_account(db,a,"wrong-password-123")
            close_account(db,a,"long-password-123")
            with self.assertRaises(PermissionError):
                login(db,"buyer-a","long-password-123")
            with self.assertRaises(PermissionError):
                account_data(db,a)
            replacement=register(db,"buyer-a","new-password-123")
            self.assertNotEqual(replacement,a)
            self.assertEqual(account_data(db,replacement)["orders"],[])
            self.assertEqual([r["id"] for r in account_data(db,b)["orders"]],[second["id"]])
            self.assertEqual(len(orders(db,config)),3)

    def test_cross_process_session_revocation(self):
        from forge_customer import Portal,change_password
        from hashlib import sha256
        from types import SimpleNamespace
        from http.cookies import SimpleCookie
        import sqlite3,time
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            account=register(db,"buyer-a","long-password-123")
            other=Portal(db)
            with closing(sqlite3.connect(db)) as conn, conn:
                salt=conn.execute("SELECT salt FROM customer_account WHERE id=?",(account,)).fetchone()[0]
            token="fixture-token"
            other.sessions[sha256(token.encode()).hexdigest()]=(time.monotonic()+60,account,"csrf",salt)
            handler=SimpleNamespace(headers={"Cookie":other.cookie_name+"="+token})
            self.assertEqual(other.identity(handler),account)
            change_password(db,account,"long-password-123","new-password-123")
            self.assertIsNone(other.identity(handler))
            close_account(db,account,"new-password-123")
            replacement=register(db,"buyer-a","new-password-456")
            self.assertNotEqual(account,replacement)

    def test_login_epoch_is_bound_to_verified_password(self):
        from forge_customer import Portal,_login_identity,change_password
        from hashlib import sha256
        from types import SimpleNamespace
        import time
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            account=register(db,"buyer-a","long-password-123")
            verified_id,verified_salt=_login_identity(db,"buyer-a","long-password-123")
            self.assertEqual(verified_id,account)
            change_password(db,account,"long-password-123","new-password-123")
            portal=Portal(db)
            token="stale-login"
            portal.sessions[sha256(token.encode()).hexdigest()]=(time.monotonic()+60,account,"csrf",verified_salt)
            handler=SimpleNamespace(headers={"Cookie":portal.cookie_name+"="+token})
            self.assertIsNone(portal.identity(handler))
            self.assertNotEqual(_login_identity(db,"buyer-a","new-password-123")[1],verified_salt)

    def test_history_page_and_note_minimization(self):
        from forge_customer import order_history_page
        from forge_commerce import update_contact,clear_contact_notes,customers
        import sqlite3,json
        config={"currency":"PHP","variants":[{"sku":"item","item":"Item","label":"Standard","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            a=register(db,"buyer-a","long-password-123")
            b=register(db,"buyer-b","long-password-456")
            fields={"name":"Buyer","email":"same@example.invalid","qty-item":"1"}
            self.assertEqual(order_history_page(db,a)["total"],0)
            ids=[submit(db,config,fields,a)["id"] for _ in range(27)]
            submit(db,config,fields,b)
            self.assertEqual(order_history_page(db,a)["total"],27)
            self.assertEqual([r[0] for r in order_history_page(db,a)["rows"]],list(reversed(ids[2:])))
            self.assertEqual([r[0] for r in order_history_page(db,a,2)["rows"]],list(reversed(ids[:2])))
            self.assertEqual(len(account_data(db,a)["orders"]),27)
            for bad in (0,True,100001):
                with self.assertRaises(ValueError):
                    order_history_page(db,a,bad)
            customer=customers(db,config)[0]["id"]
            update_contact(db,config,customer,0,"follow-up","Current confidential note")
            with closing(sqlite3.connect(db)) as conn, conn:
                event=conn.execute("SELECT current FROM cart_contact_event").fetchone()[0]
                self.assertNotIn("Current confidential note",event)
                conn.execute("INSERT INTO cart_contact_event(customer_id,previous,current) VALUES (?,?,?)",(customer,json.dumps({"label":"new","note":"Old private text"}),json.dumps({"label":"follow-up","note":"Other private text"})))
            with self.assertRaises(ValueError):
                clear_contact_notes(db,config,customer,0)
            self.assertEqual(clear_contact_notes(db,config,customer,1),2)
            self.assertEqual(customers(db,config)[0]["note"],"")
            self.assertEqual(customers(db,config)[0]["label"],"follow-up")
            with closing(sqlite3.connect(db)) as conn, conn:
                events=conn.execute("SELECT previous,current FROM cart_contact_event").fetchall()
                self.assertEqual(len(events),3)
                self.assertNotIn("private text",str(events))
                self.assertNotIn("confidential note",str(events))
            self.assertEqual(len(orders(db,config)),28)

    def test_retention_review_is_read_only_and_uses_closure(self):
        import sqlite3
        from forge_commerce import retention_review
        config={"currency":"PHP","variants":[{"sku":"item","item":"Item","label":"Standard","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            self.assertEqual(retention_review(db)["older"],0)
            self.assertFalse(db.exists())
            a=register(db,"buyer-a","long-password-123")
            fields={"name":"Buyer","email":"buyer@example.invalid","qty-item":"1"}
            old=submit(db,config,fields,a)["id"]
            recent=submit(db,config,fields)["id"]
            active=submit(db,config,fields)["id"]
            unknown=submit(db,config,fields)["id"]
            guest=submit(db,config,fields)["id"]
            for identity in (old,recent,unknown,guest):
                transition(db,config,identity,"cancelled")
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("UPDATE cart_order SET created_at=datetime('now','-500 days')")
                conn.execute("UPDATE cart_event SET created_at=datetime('now','-400 days') WHERE order_id IN (?,?)",(old,guest))
                conn.execute("DELETE FROM cart_event WHERE order_id=?",(unknown,))
            before=db.read_bytes()
            report=retention_review(db)
            self.assertEqual((report["older"],report["account_linked"],report["unlinked"],report["unknown_closure"],report["active"]),(2,1,1,1,1))
            self.assertEqual({row["id"] for row in report["sample"]},{old,guest})
            self.assertNotIn("buyer@example.invalid",str(report))
            self.assertEqual(retention_review(db,730)["older"],0)
            self.assertEqual(db.read_bytes(),before)
            for bad in (True,0,31,365.0):
                with self.assertRaises(ValueError):
                    retention_review(db,bad)
