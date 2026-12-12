
import json,tempfile,unittest
from pathlib import Path
from forge_commerce import normalize,submit,orders,customers,stock,transition,history
from forge_generate import generate
class CommerceTests(unittest.TestCase):
    def test_multi_item_atomic_allocation(self):
        config={"currency":"PHP","variants":[{"sku":"red","item":"Shirt","label":"Red","price_minor":49900,"stock":3},{"sku":"blue","item":"Shirt","label":"Blue","price_minor":59900,"stock":1}]}
        files=generate("Store","retail","",["Shirt"],commerce=config)
        self.assertIn('action="/cart"',files["index.html"])
        self.assertNotIn('action="/request"',files["index.html"])
        self.assertEqual(json.loads(files["QUALITY.json"])["passed"],json.loads(files["QUALITY.json"])["total"])
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"orders.db"
            first=submit(db,config,{"name":"Customer","email":"test@example.invalid","qty-red":"2","qty-blue":"1"})
            second=submit(db,config,{"name":"Customer","email":"test@example.invalid","qty-red":"1","qty-blue":"1"})
            self.assertEqual(first["total_minor"],159700)
            self.assertEqual(len(customers(db,config)),1)
            from forge_commerce import stock_history
            transition(db,config,first["id"],"accepted")
            self.assertEqual(stock_history(db,config,"red")[0]["reason"],"allocated")
            self.assertEqual(stock(db,config),{"blue":0,"red":1})
            with self.assertRaises(ValueError):
                transition(db,config,second["id"],"accepted")
            self.assertEqual(stock(db,config),{"blue":0,"red":1})
            self.assertEqual(len(stock_history(db,config,"red")),1)
            transition(db,config,first["id"],"cancelled")
            self.assertEqual(stock_history(db,config,"red")[0]["reason"],"released")
            self.assertEqual(stock(db,config),{"blue":1,"red":3})
            with self.assertRaises(ValueError):
                transition(db,config,first["id"],"cancelled")
            transition(db,config,second["id"],"accepted")
            transition(db,config,second["id"],"fulfilled")
            self.assertEqual([e["status"] for e in history(db,config,second["id"])],["accepted","fulfilled"])
            stock(db,config,"red",7)
            self.assertEqual([e["reason"] for e in stock_history(db,config,"red")],["manual","allocated","released","allocated"])
            self.assertEqual(stock_history(db,config,"red")[0]["current"],7)
            with self.assertRaises(ValueError):
                submit(db,config,{"name":"Customer","email":"test@example.invalid","qty-red":"1","price":"1"})
        with self.assertRaises(ValueError):
            generate("Store","retail","",["Shirt"],commerce=config,business_settings={"stock":{"Shirt":5}})

    def test_contact_notes_optimistic_revision(self):
        from forge_commerce import update_contact
        config={"currency":"PHP","variants":[{"sku":"a","item":"Item","label":"A","price_minor":100,"stock":2}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"orders.db"
            submit(db,config,{"name":"Buyer","email":"buyer@example.invalid","qty-a":"1"})
            contact=customers(db,config)[0]
            self.assertEqual(contact["revision"],0)
            self.assertEqual(update_contact(db,config,contact["id"],0,"follow-up","Confirm pickup"),1)
            with self.assertRaises(ValueError):
                update_contact(db,config,contact["id"],0,"closed","Stale note")
            self.assertEqual(customers(db,config)[0]["note"],"Confirm pickup")

    def test_bounded_cart_pages_and_consistent_counts(self):
        from forge_commerce import order_page
        config={"currency":"PHP","variants":[{"sku":"a","item":"Item","label":"A","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"orders.db"
            ids=[submit(db,config,{"name":"Buyer","email":"buyer@example.invalid","qty-a":"1"})["id"] for _ in range(55)]
            transition(db,config,ids[0],"accepted")
            transition(db,config,ids[1],"cancelled")
            page=order_page(db,config)
            self.assertEqual(page["total"],55)
            self.assertEqual(page["counts"],{"pending":53,"accepted":1,"cancelled":1})
            self.assertEqual([r["id"] for r in page["rows"]],list(reversed(ids[5:])))
            pending=order_page(db,config,"pending",50,50)
            self.assertEqual(pending["total"],53)
            self.assertEqual([r["id"] for r in pending["rows"]],list(reversed(ids[2:5])))
            self.assertEqual(order_page(db,config,"fulfilled")["rows"],[])
            for args in (("unknown",50,0),("all",101,0),("all",True,0),("all",50,-1)):
                with self.assertRaises(ValueError):
                    order_page(db,config,*args)

    def test_contact_history_is_bounded_and_contact_scoped(self):
        from forge_commerce import contact_orders,contact_page
        config={"currency":"PHP","variants":[{"sku":"a","item":"Item","label":"A","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"orders.db"
            for email in ("a@example.invalid","b@example.invalid","a@example.invalid"):
                submit(db,config,{"name":"Buyer","email":email,"qty-a":"1"})
            cid=contact_page(db,config)["rows"][0]["id"]
            first=contact_orders(db,config,cid,limit=1)
            self.assertEqual(first["total"],2)
            self.assertEqual([row["id"] for row in first["rows"]],[3])
            self.assertEqual([row["id"] for row in contact_orders(db,config,cid,limit=1,offset=1)["rows"]],[1])
            self.assertEqual(contact_orders(db,config,cid,"fulfilled")["total"],0)
            self.assertEqual(first["counts"],{"pending":2})
            with self.assertRaises(LookupError):
                contact_orders(db,config,999)
            for cid in (True,-1,2**63,"1"):
                with self.assertRaises(ValueError):
                    contact_orders(db,config,cid)

    def test_contact_search_unicode_without_changing_identity(self):
        from forge_commerce import contact_page
        config={"currency":"PHP","variants":[{"sku":"a","item":"Item","label":"A","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"orders.db"
            for name,email in (("JOSE\u0301 Dela Cruz","one@example.invalid"),("José Dela Cruz","two@example.invalid"),("Jose Dela Cruz","three@example.invalid"),("Straße","four@example.invalid"),("山田","five@example.invalid")):
                submit(db,config,{"name":name,"email":email,"qty-a":"1"})
            result=contact_page(db,config,search="josé")
            self.assertEqual(result["total"],2)
            self.assertEqual([row["email"] for row in result["rows"]],["one@example.invalid","two@example.invalid"])
            self.assertEqual(result["rows"][0]["name"],"JOSE\u0301 Dela Cruz")
            self.assertEqual(contact_page(db,config,search="jose")["total"],1)
            self.assertEqual(contact_page(db,config,search="STRASSE")["total"],1)
            self.assertEqual(contact_page(db,config,search="山田")["total"],1)
            self.assertEqual(contact_page(db,config)["total"],5)

    def test_contact_pages_preserve_order_counts_and_notes(self):
        from forge_commerce import contact_page,update_contact
        config={"currency":"PHP","variants":[{"sku":"a","item":"Item","label":"A","price_minor":100,"stock":5}]}
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"orders.db"
            for i in range(55):
                submit(db,config,{"name":"Buyer "+str(i),"email":"buyer"+str(i)+"@example.invalid","qty-a":"1"})
            submit(db,config,{"name":"Buyer 0","email":"buyer0@example.invalid","qty-a":"1"})
            first=contact_page(db,config)
            self.assertEqual(first["total"],55)
            self.assertEqual(len(first["rows"]),50)
            self.assertEqual(first["rows"][0]["requests"],2)
            tail=contact_page(db,config,50,50)
            self.assertEqual(len(tail["rows"]),5)
            last=tail["rows"][-1]
            update_contact(db,config,last["id"],0,"follow-up","Check pickup")
            self.assertEqual(contact_page(db,config,50,50)["rows"][-1]["note"],"Check pickup")
            self.assertEqual(contact_page(db,config,50,100)["rows"],[])
            follow=contact_page(db,config,50,0,"follow-up")
            self.assertEqual(follow["total"],1)
            self.assertEqual(follow["rows"][0]["id"],last["id"])
            self.assertEqual(contact_page(db,config,50,1,"follow-up")["rows"],[])
            self.assertEqual(contact_page(db,config,50,0,"new")["total"],54)
            self.assertEqual(contact_page(db,config,50,0,"all","BUYER54@")["total"],1)
            self.assertEqual(contact_page(db,config,50,0,"new","Buyer 54")["total"],0)
            self.assertEqual(contact_page(db,config,50,0,"follow-up","Buyer 54")["rows"][0]["id"],last["id"])
            self.assertEqual(contact_page(db,config,50,0,"all","%")["total"],0)
            self.assertEqual(contact_page(db,config,50,0,"all","' OR 1=1 --")["total"],0)
            for invalid in (None,"x"*255,"\n"):
                with self.assertRaises(ValueError):
                    contact_page(db,config,search=invalid)
            for label in ("missing",None,True,["new"]):
                with self.assertRaises(ValueError):
                    contact_page(db,config,50,0,label)
            for args in ((101,0),(True,0),(50,-1)):
                with self.assertRaises(ValueError):
                    contact_page(db,config,*args)
