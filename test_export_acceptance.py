import datetime as dt
import io,json,sqlite3,subprocess,sys,tempfile,time,unittest,zipfile,socket
from contextlib import closing
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from urllib.error import HTTPError
from forge_generate import export

class ExportAcceptance(unittest.TestCase):
    def test_three_independent_sites(self):
        for industry,item in [("restaurant","Coffee"),("clinic","Consultation"),("retail","Shirt")]:
            with self.subTest(industry=industry), tempfile.TemporaryDirectory() as tmp:
                with zipfile.ZipFile(io.BytesIO(export(name="Demo",industry=industry,description="Example",items=[item],business_settings={"slot_capacity":1,"slot_minutes":30,"providers":{"Provider A":{"capacity":1,"services":[item]}}} if industry=="clinic" else None,pages=[{"slug":"about-team","title":"Team","body":"Independent navigation"}]))) as z:
                    z.extractall(tmp)
                with socket.socket() as s:
                    s.bind(("127.0.0.1",0))
                    port=s.getsockname()[1]
                server=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    base=f"http://127.0.0.1:{port}"
                    for _ in range(50):
                        try:
                            with urlopen(base,timeout=1) as response:
                                self.assertIn(item,response.read().decode())
                            break
                        except OSError:
                            time.sleep(.1)
                    else:
                        self.fail("Export server did not start")
                    with urlopen(base+"/about-team.html",timeout=3) as response:
                        body=response.read().decode()
                        self.assertIn("Independent navigation",body)
                        self.assertIn('href="index.html"',body)
                    with urlopen(base+"/index.html",timeout=3) as response:
                        self.assertIn('href="about-team.html"',response.read().decode())
                    for forbidden in ("/project.json","/requests.db","/server.py","/missing.html"):
                        with self.assertRaises(HTTPError) as error:
                            urlopen(base+forbidden,timeout=3)
                        self.assertEqual(error.exception.code,404)
                    details={"quantity":"2"} if industry=="retail" else {"date":(dt.date.today()+dt.timedelta(days=1)).isoformat(),"time":"10:30"}
                    if industry=="restaurant":
                        details["party"]="3"
                    if industry=="clinic":
                        details["provider"]="Provider A"
                    def submit(value,fields=details):
                        return urlopen(Request(base+"/request",data=urlencode({"name":"Customer","item":value,**fields}).encode(),headers={"Origin":base}),timeout=3)
                    with submit(item) as response:
                        self.assertEqual(response.status,201)
                    with self.assertRaises(HTTPError) as error:
                        submit("Unknown")
                    self.assertEqual(error.exception.code,400)
                    with self.assertRaises(HTTPError) as error:
                        submit(item,{})
                    self.assertEqual(error.exception.code,400)
                    with closing(sqlite3.connect(Path(tmp)/"requests.db")) as db, db:
                        self.assertEqual(db.execute("SELECT name,item,industry,status FROM requests").fetchall(),[("Customer",item,industry,"pending")])
                    listed=json.loads(subprocess.check_output([sys.executable,"server.py","--list-requests"],cwd=tmp))
                    self.assertEqual(listed[0]["industry"],industry)
                    subprocess.check_call([sys.executable,"server.py","--set-status","1","accepted"],cwd=tmp)
                    with closing(sqlite3.connect(Path(tmp)/"requests.db")) as db, db:
                        self.assertEqual(db.execute("SELECT status FROM requests").fetchone(),("accepted",))
                    if industry=="clinic":
                        subprocess.check_call([sys.executable,"server.py","--reschedule","1",details["date"],"11:30"],cwd=tmp)
                        changes=json.loads(subprocess.check_output([sys.executable,"server.py","--booking-history","1"],cwd=tmp))
                        self.assertEqual(changes[0]["current"]["time"],"11:30")
                    subprocess.check_call([sys.executable,"server.py","--set-status","1","fulfilled"],cwd=tmp)
                    events=json.loads(subprocess.check_output([sys.executable,"server.py","--history","1"],cwd=tmp))
                    self.assertEqual([e["status"] for e in events],["accepted","fulfilled"])
                finally:
                    server.terminate()
                    server.wait(timeout=5)
