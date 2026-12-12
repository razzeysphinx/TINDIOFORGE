import tempfile
import sqlite3
from contextlib import closing
import unittest
from pathlib import Path
from export_request_server import save_request,details_for,set_status,list_requests
from forge_generate import generate

class RequestTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            self.assertEqual(save_request(db,"Customer","Item"),1)
            with closing(sqlite3.connect(db)) as conn, conn:
                self.assertEqual(conn.execute("SELECT name,item FROM requests").fetchone(),("Customer","Item"))
            with self.assertRaises(ValueError):
                save_request(db,"","Item")
    def test_status_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            save_request(db,"Customer","Item","retail",details_for("retail",{"quantity":"2"}))
            self.assertEqual(list_requests(db)[0]["details"],{"quantity":2})
            set_status(db,1,"declined")
            self.assertEqual(list_requests(db)[0]["status"],"declined")
            with self.assertRaises(ValueError):
                set_status(db,1,"accepted")
            for details in ({"quantity":"0"},{"quantity":"101"},{"quantity":"x"},{}):
                with self.assertRaises(ValueError):
                    details_for("retail",details)
    def test_exports(self):
        for industry in ("restaurant","clinic","retail"):
            files=generate("Business",industry,"",["Item"])
            self.assertIn('action="/request"',files["index.html"])
            compile(files["server.py"],"server.py","exec")
