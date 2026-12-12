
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
