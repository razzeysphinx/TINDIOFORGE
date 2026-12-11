import io,json,sqlite3,subprocess,sys,tempfile,time,unittest,zipfile,socket
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from urllib.error import HTTPError
from forge_generate import export

class ExportAcceptance(unittest.TestCase):
    def test_three_independent_sites(self):
        for industry,item in [("restaurant","Coffee"),("clinic","Consultation"),("retail","Shirt")]:
            with self.subTest(industry=industry), tempfile.TemporaryDirectory() as tmp:
                with zipfile.ZipFile(io.BytesIO(export(name="Demo",industry=industry,description="Example",items=[item]))) as z:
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
                    def submit(value):
                        return urlopen(Request(base+"/request",data=urlencode({"name":"Customer","item":value}).encode(),headers={"Origin":base}),timeout=3)
                    with submit(item) as response:
                        self.assertEqual(response.status,201)
                    with self.assertRaises(HTTPError) as error:
                        submit("Unknown")
                    self.assertEqual(error.exception.code,400)
                    with sqlite3.connect(Path(tmp)/"requests.db") as db:
                        self.assertEqual(db.execute("SELECT name,item FROM requests").fetchall(),[("Customer",item)])
                finally:
                    server.terminate()
                    server.wait(timeout=5)
