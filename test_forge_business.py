import datetime as dt,tempfile,unittest
from pathlib import Path
from export_request_server import save_request,set_status,inventory,calendar,list_requests
from forge_business import normalize
from forge_generate import generate

class BusinessTests(unittest.TestCase):
    def test_capacity_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            settings=normalize("clinic",["Consultation"],{"slot_capacity":1})
            details={"date":(dt.date.today()+dt.timedelta(days=1)).isoformat(),"time":"10:00"}
            for _ in range(2):
                save_request(db,"Client","Consultation","clinic",details)
            set_status(db,1,"accepted",settings)
            with self.assertRaises(ValueError):
                set_status(db,2,"accepted",settings)
            self.assertEqual(len(calendar(db)),1)
            self.assertEqual(list_requests(db)[1]["status"],"pending")
    def test_stock_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            settings=normalize("retail",["Shirt"],{"stock":{"Shirt":3}})
            for _ in range(2):
                save_request(db,"Client","Shirt","retail",{"quantity":2})
            set_status(db,1,"accepted",settings)
            self.assertEqual(inventory(db,settings),{"Shirt":1})
            with self.assertRaises(ValueError):
                set_status(db,2,"accepted",settings)
            self.assertEqual(inventory(db,settings),{"Shirt":1})
            inventory(db,settings,"Shirt",4)
            set_status(db,2,"accepted",settings)
            self.assertEqual(inventory(db,settings),{"Shirt":2})
            with self.assertRaises(ValueError):
                set_status(db,2,"accepted",settings)
            self.assertEqual(inventory(db,settings),{"Shirt":2})
    def test_config_validation(self):
        for bad in ({"slot_capacity":1},{"stock":{"Unknown":3}},{"stock":{"Shirt":-1}}):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Shirt"],business_settings=bad)

    def test_overlap_snapshot_and_cancellation(self):
        from export_request_server import history
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            day=(dt.date.today()+dt.timedelta(days=1)).isoformat()
            settings=normalize("clinic",["Consultation"],{"slot_capacity":1,"slot_minutes":60})
            for when in ("10:00","10:30","11:00"):
                save_request(db,"Client","Consultation","clinic",{"date":day,"time":when})
            set_status(db,1,"accepted",settings)
            changed=normalize("clinic",["Consultation"],{"slot_capacity":1,"slot_minutes":15})
            with self.assertRaises(ValueError):
                set_status(db,2,"accepted",changed)
            set_status(db,3,"accepted",settings)
            set_status(db,1,"cancelled",settings)
            set_status(db,2,"accepted",changed)
            self.assertEqual([r["status"] for r in list_requests(db)],["cancelled","accepted","accepted"])
            self.assertEqual([r["status"] for r in history(db,1)],["accepted","cancelled"])
    def test_cancellation_restores_stock_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            settings=normalize("retail",["Shirt"],{"stock":{"Shirt":5}})
            for _ in range(2):
                save_request(db,"Client","Shirt","retail",{"quantity":2})
            set_status(db,1,"accepted",settings)
            set_status(db,1,"cancelled",settings)
            self.assertEqual(inventory(db,settings),{"Shirt":5})
            with self.assertRaises(ValueError):
                set_status(db,1,"cancelled",settings)
            set_status(db,2,"accepted",settings)
            set_status(db,2,"fulfilled",settings)
            with self.assertRaises(ValueError):
                set_status(db,2,"cancelled",settings)
            self.assertEqual(inventory(db,settings),{"Shirt":3})

    def test_provider_capacity_and_service_eligibility(self):
        from export_request_server import details_for
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            settings=normalize("clinic",["Consultation","Treatment"],{"slot_capacity":2,"slot_minutes":60,"providers":{"A":{"capacity":1,"services":["Consultation"]},"B":{"capacity":1,"services":["Consultation","Treatment"]}}})
            day=(dt.date.today()+dt.timedelta(days=1)).isoformat()
            fields={"date":day,"time":"10:00"}
            for provider,item in (("A","Consultation"),("B","Treatment"),("A","Consultation")):
                save_request(db,"Client",item,"clinic",details_for("clinic",dict(fields,provider=provider),settings,item))
            set_status(db,1,"accepted",settings)
            set_status(db,2,"accepted",settings)
            with self.assertRaises(ValueError):
                set_status(db,3,"accepted",settings)
            set_status(db,2,"cancelled",settings)
            with self.assertRaises(ValueError):
                set_status(db,3,"accepted",settings)
            set_status(db,1,"cancelled",settings)
            set_status(db,3,"accepted",settings)
            self.assertEqual(calendar(db)[0]["details"]["provider"],"A")
            with self.assertRaises(ValueError):
                details_for("clinic",dict(fields,provider="A"),settings,"Treatment")
            self.assertIn('name="provider"',generate("Clinic","clinic","",["Consultation","Treatment"],business_settings=settings)["index.html"])

    def test_hours_and_atomic_reschedule(self):
        from export_request_server import details_for,reschedule,booking_history
        from forge_hours import DAYS
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            day=(dt.date.today()+dt.timedelta(days=2))
            later=day+dt.timedelta(days=1)
            settings=normalize("clinic",["Consultation"],{"slot_capacity":1,"slot_minutes":60,"hours":{"weekly":{d:[["09:00","17:00"]] for d in DAYS},"exceptions":{later.isoformat():[]},"step":15}})
            for when in ("10:00","12:00"):
                details=details_for("clinic",{"date":day.isoformat(),"time":when},settings,"Consultation")
                save_request(db,"Client","Consultation","clinic",details)
            for i in (1,2):
                set_status(db,i,"accepted",settings)
            for date,when in ((day.isoformat(),"12:30"),(day.isoformat(),"16:30"),(day.isoformat(),"10:07"),(later.isoformat(),"10:00")):
                with self.assertRaises(ValueError):
                    reschedule(db,1,date,when,settings)
            self.assertEqual(list_requests(db)[0]["details"]["time"],"10:00")
            self.assertEqual(booking_history(db,1),[])
            reschedule(db,1,day.isoformat(),"11:00",settings)
            self.assertEqual(list_requests(db)[0]["details"]["time"],"11:00")
            self.assertEqual(len(booking_history(db,1)),1)

    def test_request_pagination_and_legacy_schema(self):
        from export_request_server import request_page
        from contextlib import closing
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("CREATE TABLE requests(id INTEGER PRIMARY KEY, name TEXT NOT NULL, item TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
                conn.execute("INSERT INTO requests(name,item) VALUES ('Legacy','Item')")
            self.assertEqual(request_page(db)["rows"][0]["industry"],"legacy")
            ids=[save_request(db,"Client","Item") for _ in range(54)]
            set_status(db,ids[0],"declined")
            set_status(db,ids[1],"cancelled")
            page=request_page(db)
            self.assertEqual(page["total"],55)
            self.assertEqual(page["counts"],{"pending":53,"declined":1,"cancelled":1})
            self.assertEqual([r["id"] for r in page["rows"]],list(reversed(ids[4:])))
            tail=request_page(db,"pending",50,50)
            self.assertEqual(tail["total"],53)
            self.assertEqual([r["id"] for r in tail["rows"]],[5,4,1])
            self.assertEqual(request_page(db,"accepted")["rows"],[])
            for args in (("bad",50,0),("all",101,0),("all",True,0),("all",50,-1)):
                with self.assertRaises(ValueError):
                    request_page(db,*args)

    def test_daily_schedule_snapshot_overlap_and_pagination(self):
        from export_request_server import request_day
        from contextlib import closing
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"requests.db"
            day=dt.date.today()+dt.timedelta(days=2)
            later=day+dt.timedelta(days=1)
            settings=normalize("clinic",["Consultation"],{"slot_capacity":2,"slot_minutes":60,"providers":{"A":{"capacity":2,"services":["Consultation"]}}})
            a=save_request(db,"Private name","Consultation","clinic",{"date":day.isoformat(),"time":"23:30","provider":"A"})
            set_status(db,a,"accepted",settings)
            b=save_request(db,"Pending name","Consultation","clinic",{"date":later.isoformat(),"time":"09:00","provider":"A"})
            c=save_request(db,"Cancelled name","Consultation","clinic",{"date":later.isoformat(),"time":"10:00","provider":"A"})
            set_status(db,c,"cancelled",settings)
            legacy=save_request(db,"Legacy name","Consultation","clinic",{"date":later.isoformat(),"time":"12:00"})
            with closing(sqlite3.connect(db)) as conn,conn:
                conn.execute("UPDATE requests SET status='accepted' WHERE id=?",(legacy,))
            report=request_day(db,later.isoformat())
            self.assertEqual(report["total"],3)
            self.assertEqual([row["id"] for row in report["rows"]],[a,b,legacy])
            self.assertEqual(report["rows"][0]["end"],later.isoformat()+"T00:30:00")
            self.assertTrue(report["rows"][0]["recorded"])
            self.assertFalse(report["rows"][2]["recorded"])
            self.assertIsNone(report["rows"][2]["end"])
            self.assertNotIn("Private name",str(report))
            self.assertEqual(request_day(db,later.isoformat(),"accepted",1,1)["rows"][0]["id"],legacy)
            self.assertEqual(request_day(db,later.isoformat(),"pending")["total"],1)
            self.assertEqual([row["id"] for row in request_day(db,later.isoformat(),provider="A")["rows"]],[a,b])
            self.assertEqual([row["id"] for row in request_day(db,later.isoformat(),provider="")["rows"]],[legacy])
            self.assertEqual(request_day(db,later.isoformat(),"pending",provider="A")["total"],1)
            self.assertEqual(request_day(db,later.isoformat(),provider="Missing")["total"],0)
            with self.assertRaises(ValueError):
                request_day(db,later.isoformat(),provider=True)
            self.assertEqual(request_day(db,day.isoformat())["total"],1)
            for args in (("bad",),("9999-12-31",),(day.isoformat(),"cancelled"),(day.isoformat(),"all",101)):
                with self.assertRaises(ValueError):
                    request_day(db,*args)
