import unittest
import threading
import json
from http.server import HTTPServer
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from forge_registry import Registry
from forge_service import ForgeService
from forge_web import handler

class WebTests(unittest.TestCase):
    def test_http_lifecycle(self):
        ready=threading.Event()
        state={}
        def worker():
            registry=Registry(":memory:")
            service=ForgeService(registry)
            service.auth.create_account("admin","long-password-1","admin")
            with HTTPServer(("127.0.0.1",0),handler(service)) as server:
                state["server"]=server
                ready.set()
                server.serve_forever()
            registry.close()
        thread=threading.Thread(target=worker,daemon=True)
        thread.start()
        self.assertTrue(ready.wait(5))
        server=state["server"]
        self.addCleanup(thread.join,5)
        self.addCleanup(server.shutdown)
        base="http://127.0.0.1:"+str(server.server_port)
        def request(path,data=None,token=None):
            headers={"Content-Type":"application/json"}
            if token:
                headers["Authorization"]="Bearer "+token
            with urlopen(Request(base+path,data=None if data is None else json.dumps(data).encode(),headers=headers),timeout=5) as response:
                return json.load(response)
        self.assertEqual(request("/health"),{"status":"ok"})
        with self.assertRaises(HTTPError) as error:
            request("/resources")
        self.assertEqual(error.exception.code,403)
        token=request("/login",{"username":"admin","password":"long-password-1"})["token"]
        request("/resources",{"name":"owner/repo","category":"ui","sha":"a"*40,"license":"MIT"},token)
        self.assertEqual(len(request("/resources",token=token)),1)
        request("/logout",{},token)
        with self.assertRaises(HTTPError):
            request("/resources",token=token)
