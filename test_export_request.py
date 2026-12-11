import tempfile
import sqlite3
import unittest
from pathlib import Path
from export_request_server import save_request
from forge_generate import generate

class RequestTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            self.assertEqual(save_request(db,"Customer","Item"),1)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT name,item FROM requests").fetchone(),("Customer","Item"))
            with self.assertRaises(ValueError):
                save_request(db,"","Item")
    def test_exports(self):
        for industry in ("restaurant","clinic","retail"):
            files=generate("Business",industry,"",["Item"])
            self.assertIn('action="/request"',files["index.html"])
            compile(files["server.py"],"server.py","exec")
