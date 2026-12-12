import io,json,subprocess,sys,tempfile,time,unittest,zipfile,socket,re
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from forge_generate import export

class OperatorTests(unittest.TestCase):
    def test_independent_operator_auth_and_stock(self):
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(io.BytesIO(export(name="Store",industry="retail",description="",items=["Shirt"],business_settings={"stock":{"Shirt":5}}))) as z:
                z.extractall(tmp)
            subprocess.check_call([sys.executable,"-c","from server import save_request; save_request('requests.db','<script>','Shirt','retail',{'quantity':2})"],cwd=tmp)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0))
                port=sock.getsockname()[1]
            code="import server,forge_operator; forge_operator.serve(server.ROOT,server,'fixture-password-123',"+str(port)+")"
            proc=subprocess.Popen([sys.executable,"-c",code],cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            base="http://127.0.0.1:"+str(port)
            client=build_opener(HTTPCookieProcessor(CookieJar()))
            def post(path,data,origin=base):
                return client.open(Request(base+path,data=urlencode(data).encode(),headers={"Origin":origin}),timeout=3)
            try:
                for _ in range(50):
                    try:
                        with client.open(base,timeout=1) as response:
                            login=response.read().decode()
                        break
                    except OSError:
                        time.sleep(.1)
                else:
                    self.fail("Operator server did not start")
                self.assertNotIn("Request #1",login)
                with client.open(base+"/schedule") as response:
                    self.assertNotIn("Daily booking schedule",response.read().decode())
                with self.assertRaises(HTTPError) as e:
                    post("/status",{"id":1,"status":"accepted","csrf":"fake"})
                self.assertEqual(e.exception.code,403)
                with self.assertRaises(HTTPError) as e:
                    post("/login",{"password":"fixture-password-123"},origin="https://example.invalid")
                self.assertEqual(e.exception.code,403)
                with post("/login",{"password":"fixture-password-123"}) as response:
                    body=response.read().decode()
                self.assertIn("Request #1",body)
                self.assertIn("&lt;script&gt;",body)
                self.assertNotIn("<script>",body)
                self.assertIn('href="/schedule"',body)
                with client.open(base+"/schedule") as response:
                    schedule=response.read().decode()
                self.assertIn("Daily booking schedule",schedule)
                self.assertIn("0 matching schedule entries",schedule)
                self.assertNotIn("Request #1",schedule)
                self.assertIn('name="provider"',schedule)
                with client.open(base+"/schedule?provider=unassigned") as response:
                    self.assertIn('value="unassigned" selected',response.read().decode())
                with self.assertRaises(HTTPError) as e:
                    client.open(base+"/schedule?provider=unknown")
                self.assertEqual(e.exception.code,400)
                with self.assertRaises(HTTPError) as e:
                    client.open(base+"/schedule?day=bad")
                self.assertEqual(e.exception.code,400)
                with client.open(base+"/?status=accepted") as response:
                    self.assertNotIn("Request #1",response.read().decode())
                with client.open(base+"/?status=pending") as response:
                    self.assertIn("Request #1",response.read().decode())
                with self.assertRaises(HTTPError) as e:
                    client.open(base+"/?status=bad")
                self.assertEqual(e.exception.code,400)
                csrf=re.search(r'name="csrf" value="([^"]+)"',body)[1]
                with self.assertRaises(HTTPError) as e:
                    post("/status",{"id":1,"status":"accepted","csrf":"bad"})
                self.assertEqual(e.exception.code,403)
                with post("/status",{"id":1,"status":"accepted","csrf":csrf}) as response:
                    body=response.read().decode()
                self.assertIn('value="3"',body)
                with post("/status",{"id":1,"status":"cancelled","csrf":csrf}) as response:
                    body=response.read().decode()
                self.assertIn('value="5"',body)
                with post("/logout",{"csrf":csrf}) as response:
                    self.assertNotIn("Request #1",response.read().decode())
            finally:
                proc.terminate()
                proc.wait(timeout=5)
