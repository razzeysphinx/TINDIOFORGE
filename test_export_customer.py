import io,zipfile,tempfile,socket,subprocess,sys,time,unittest,re
from pathlib import Path
from urllib.request import build_opener,HTTPCookieProcessor,Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from forge_generate import export
class CustomerTests(unittest.TestCase):
    def test_independent_cart_and_account_isolation(self):
        config={"currency":"PHP","variants":[{"sku":"red","item":"Shirt","label":"Red","price_minor":49900,"stock":3},{"sku":"blue","item":"Shirt","label":"Blue","price_minor":59900,"stock":2}]}
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(io.BytesIO(export(name="Store",industry="retail",description="",items=["Shirt"],commerce=config))) as z:
                z.extractall(tmp)
            with socket.socket() as s:
                s.bind(("127.0.0.1",0))
                port=s.getsockname()[1]
            proc=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            base="http://127.0.0.1:"+str(port)
            a=build_opener(HTTPCookieProcessor(CookieJar()))
            b=build_opener(HTTPCookieProcessor(CookieJar()))
            guest=build_opener()
            def post(client,path,data,origin=base):
                return client.open(Request(base+path,data=urlencode(data).encode(),headers={"Origin":origin}),timeout=4)
            try:
                for _ in range(50):
                    try:
                        with urlopen(base,timeout=1):break
                    except OSError:time.sleep(.1)
                else:self.fail("Site unavailable")
                fields={"name":"Customer","email":"same@example.invalid","qty-red":"2","qty-blue":"1"}
                with post(guest,"/cart",fields) as response:
                    self.assertEqual(response.status,201)
                    self.assertIn("PHP 1597.00",response.read().decode())
                with post(a,"/account/register",{"username":"customer-a","password":"fixture-password-123"}) as response:
                    self.assertIn("Signed in as customer-a",response.read().decode())
                with post(a,"/cart",fields) as response:
                    self.assertEqual(response.status,201)
                with a.open(base+"/account") as response:
                    body=response.read().decode()
                self.assertIn("Cart #2",body)
                self.assertNotIn("Cart #1",body)
                with post(b,"/account/register",{"username":"customer-b","password":"fixture-password-456"}) as response:
                    body_b=response.read().decode()
                self.assertNotIn("Cart #2",body_b)
                with post(b,"/cart",fields) as response:
                    self.assertEqual(response.status,201)
                with b.open(base+"/account") as response:
                    body_b=response.read().decode()
                self.assertIn("Cart #3",body_b)
                self.assertNotIn("Cart #2",body_b)
                csrf=re.search(r'name="csrf" value="([^"]+)"',body)[1]
                with self.assertRaises(HTTPError) as error:
                    post(a,"/account/logout",{"csrf":"wrong"})
                self.assertEqual(error.exception.code,403)
                with post(a,"/account/logout",{"csrf":csrf}) as response:
                    self.assertNotIn("Cart #2",response.read().decode())
                with post(a,"/account/login",{"username":"customer-a","password":"fixture-password-123"}) as response:
                    self.assertIn("Cart #2",response.read().decode())
                with self.assertRaises(HTTPError) as error:
                    post(a,"/cart",fields,origin="https://example.invalid")
                self.assertEqual(error.exception.code,403)
                with a.open(base+"/account") as response:
                    body=response.read().decode()
                csrf=re.search(r'name="csrf" value="([^"]+)"',body)[1]
                self.assertIn("Red",body)
                with self.assertRaises(HTTPError) as error:
                    post(a,"/account/cancel-order",{"csrf":csrf,"order":"3"})
                self.assertEqual(error.exception.code,400)
                with post(a,"/account/cancel-order",{"csrf":csrf,"order":"2"}) as response:
                    self.assertIn("cancelled",response.read().decode())
                second=build_opener(HTTPCookieProcessor(CookieJar()))
                with post(second,"/account/login",{"username":"customer-a","password":"fixture-password-123"}) as response:
                    self.assertIn("Cart #2",response.read().decode())
                with post(a,"/account/password",{"csrf":csrf,"current":"fixture-password-123","new":"new-fixture-password-789"}) as response:
                    self.assertNotIn("Cart #2",response.read().decode())
                with second.open(base+"/account") as response:
                    self.assertNotIn("Cart #2",response.read().decode())
                with self.assertRaises(HTTPError):
                    post(a,"/account/login",{"username":"customer-a","password":"fixture-password-123"})
                with post(a,"/account/login",{"username":"customer-a","password":"new-fixture-password-789"}) as response:
                    self.assertIn("Cart #2",response.read().decode())
                import json
                with a.open(base+"/account/data") as response:
                    self.assertEqual(response.headers["Cache-Control"],"no-store")
                    data=json.load(response)
                self.assertEqual([row["id"] for row in data["orders"]],[2])
                with self.assertRaises(HTTPError) as error:
                    guest.open(base+"/account/data")
                self.assertEqual(error.exception.code,403)
                with a.open(base+"/account") as response:
                    csrf=re.search(r'name="csrf" value="([^"]+)"',response.read().decode())[1]
                with post(a,"/account/close",{"csrf":csrf,"password":"new-fixture-password-789","confirm":"yes"}) as response:
                    self.assertNotIn("Cart #2",response.read().decode())
                with self.assertRaises(HTTPError) as error:
                    a.open(base+"/account/data")
                self.assertEqual(error.exception.code,403)
                with self.assertRaises(HTTPError) as error:
                    a.open(base+"/requests.db")
                self.assertEqual(error.exception.code,404)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
