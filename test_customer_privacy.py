
import tempfile,unittest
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
            self.assertEqual(account_data(db,replacement)["orders"],[])
            self.assertEqual([r["id"] for r in account_data(db,b)["orders"]],[second["id"]])
            self.assertEqual(len(orders(db,config)),3)
