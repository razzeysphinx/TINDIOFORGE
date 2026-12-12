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
    def test_account_session_http_lifecycle(self):
        ready=threading.Event()
        state={}
        def worker():
            registry=Registry(":memory:")
            service=ForgeService(registry)
            service.auth.create_account("owner","long-password-1")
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
        def req(path,data=None,token=None):
            headers={"Content-Type":"application/json"}
            if token:
                headers["Authorization"]="Bearer "+token
            with urlopen(Request(base+path,data=None if data is None else json.dumps(data).encode(),headers=headers),timeout=5) as response:
                return json.load(response)
        creds={"username":"owner","password":"long-password-1"}
        first=req("/login",creds)["token"]
        second=req("/login",creds)["token"]
        self.assertEqual(req("/account/sessions",token=first)["active_sessions"],2)
        with self.assertRaises(HTTPError) as error:
            req("/account/revoke-others",{})
        self.assertEqual(error.exception.code,403)
        self.assertEqual(req("/account/revoke-others",{},first)["revoked"],1)
        with self.assertRaises(HTTPError) as error:
            req("/identity",token=second)
        self.assertEqual(error.exception.code,403)
        self.assertTrue(req("/account/password",{"current_password":"long-password-1","new_password":"new-password-123"},first)["changed"])
        with self.assertRaises(HTTPError) as error:
            req("/identity",token=first)
        self.assertEqual(error.exception.code,403)
        self.assertEqual(req("/identity",token=req("/login",dict(creds,password="new-password-123"))["token"])["username"],"owner")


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
        for headers,status in [({"Host":"example.invalid"},403),({"Origin":"https://example.invalid"},403)]:
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(base+"/health",headers=headers),timeout=3)
            self.assertEqual(error.exception.code,status)
        with self.assertRaises(HTTPError) as error:
            urlopen(Request(base+"/login",data=b'{"username":"a","username":"b","password":"x"}',headers={"Content-Type":"application/json"}),timeout=3)
        self.assertEqual(error.exception.code,400)
        with self.assertRaises(HTTPError) as error:
            request("/resources")
        self.assertEqual(error.exception.code,403)
        token=request("/login",{"username":"admin","password":"long-password-1"})["token"]
        request("/resources",{"name":"owner/repo","category":"ui","sha":"a"*40,"license":"MIT"},token)
        self.assertEqual(len(request("/resources",token=token)),1)
        brief={"name":"Cafe","industry":"restaurant","description":"Local","items":["Coffee"]}
        cart={"currency":"PHP","variants":[{"sku":"coffee-large","item":"Coffee","label":"Large","price_minor":12500,"stock":10}]}
        candidate={"industry":"retail","items":["Coffee"],"business_settings":{},"commerce":cart}
        with self.assertRaises(HTTPError) as error:
            request("/business/validate",candidate)
        self.assertEqual(error.exception.code,403)
        valid=request("/business/validate",candidate,token)
        self.assertEqual(valid["commerce"],cart)
        self.assertEqual(valid["business_settings"]["stock"],{})
        for bad in (
            dict(candidate,industry="restaurant"),
            dict(candidate,items=["Other"]),
            dict(candidate,business_settings={"slot_capacity":8}),
            dict(candidate,business_settings={"stock":{"Coffee":10}}),
            dict(candidate,commerce=dict(cart,currency="XXX")),
            dict(candidate,commerce=dict(cart,variants=[dict(cart["variants"][0],price_minor=True)])),
            dict(candidate,commerce=dict(cart,variants=cart["variants"]*2)),
            dict(candidate,extra=True),
        ):
            with self.assertRaises(HTTPError) as error:
                request("/business/validate",bad,token)
            self.assertEqual(error.exception.code,400)
        self.assertIsNone(request("/business/validate",dict(candidate,commerce=None),token)["commerce"])
        self.assertEqual(request("/business/presets",token=token),[])
        self.assertEqual(request("/projects",token=token),[])
        from test_forge_application import CONFIG
        with self.assertRaises(HTTPError) as error:
            request("/application/validate",{"application":CONFIG,"items":["Coffee"]})
        self.assertEqual(error.exception.code,403)
        self.assertEqual(request("/application/validate",{"application":CONFIG,"items":["Coffee"]},token)["addon"]["minimum_quantity"],1)
        with self.assertRaises(HTTPError) as error:
            request("/application/validate",{"application":CONFIG,"items":None},token)
        self.assertEqual(error.exception.code,400)
        test_payload={"application":CONFIG,"items":["Coffee"],"values":{"item":"Coffee","quantity":"3","addon":"yes"}}
        with self.assertRaises(HTTPError) as error:
            request("/application/test",test_payload)
        self.assertEqual(error.exception.code,403)
        result=request("/application/test",test_payload,token)
        self.assertEqual(result["total_minor"],40000)
        self.assertEqual(result["addon_minor"],2500)
        boundary_payload={"application":CONFIG,"items":["Coffee"]}
        with self.assertRaises(HTTPError) as error:
            request("/application/boundaries",boundary_payload)
        self.assertEqual(error.exception.code,403)
        report=request("/application/boundaries",boundary_payload,token)
        self.assertEqual([row["quantity"] for row in report["cases"]],[1,10])
        self.assertEqual(report["cases"][0]["all_eligible_minor"],15000)
        scenarios=dict(boundary_payload,cases=[{"name":"Expected result","values":{"item":"Coffee","quantity":"1"},"expected_total_minor":12500}])
        with self.assertRaises(HTTPError) as error:
            request("/application/scenarios",scenarios)
        self.assertEqual(error.exception.code,403)
        self.assertEqual(request("/application/scenarios",scenarios,token)["passed"],1)
        for bad in (dict(test_payload,values={"item":"Coffee","quantity":"0"}),dict(test_payload,values={"item":"Coffee","quantity":"3","price_minor":"0"}),dict(test_payload,application=None),dict(test_payload,extra=True),dict(test_payload,application=dict(CONFIG,addon=dict(CONFIG["addon"],minimum_quantity=4)))):
            with self.assertRaises(HTTPError) as error:
                request("/application/test",bad,token)
            self.assertEqual(error.exception.code,400)
        self.assertEqual(request("/projects",token=token),[])
        from test_forge_site_motion import OBJ_FIXTURE
        model=dict(mode="obj-mesh-viewer",title="Imported geometry",asset_ids=[],intensity=60,progress=50,duration=1200,obj=OBJ_FIXTURE,description="Actual mesh",authorized=True)
        with self.assertRaises(HTTPError) as error:
            request("/motion/validate-model",model)
        self.assertEqual(error.exception.code,403)
        self.assertEqual(request("/motion/validate-model",model,token),{"ok":True})
        for bad in (dict(model,authorized=False),dict(model,description="")):
            with self.assertRaises(HTTPError) as error:
                request("/motion/validate-model",bad,token)
            self.assertEqual(error.exception.code,400)
        with self.assertRaises(HTTPError) as error:
            request("/motion/validate-model",dict(model,obj="mtllib remote.mtl"),token)
        self.assertEqual(error.exception.code,400)
        model_saved=request("/projects/save",{"brief":dict(brief,canvas_motion=model)},token)
        loaded=next(row["brief"] for row in request("/projects",token=token) if row["id"]==model_saved["id"])
        self.assertEqual(loaded["canvas_motion"],model)
        self.assertIn("Actual mesh",request("/preview",loaded,token)["html"])
        self.assertNotIn('<script src="forge-site-motion.js"',request("/preview",loaded,token)["html"])
        saved=request("/projects/save",{"brief":brief},token)
        self.assertIn(saved["id"],[row["id"] for row in request("/projects",token=token)])
        self.assertIn("Coffee",request("/preview",brief,token)["html"])
        large_blocks=[dict(component="feature-grid",title="Authored "+str(i),rows=[dict(label="Fact "+str(j),value="x"*450) for j in range(6)]) for i in range(12)]
        large_brief=dict(brief,component_blocks=large_blocks)
        self.assertGreater(len(json.dumps(large_brief).encode()),16384)
        self.assertIn("Authored 11",request("/preview",large_brief,token)["html"])
        self.assertIn("index.html",[row["path"] for row in request("/source/list",large_brief,token)])
        large_section=dict(blocks=large_blocks,canvas=[dict(key="component:"+str(i),span="full") for i in range(12)])
        self.assertIn("Authored 11",request("/sections/preview",large_section,token)["html"])
        with self.assertRaises(HTTPError) as error:
            request("/preview",large_brief)
        self.assertEqual(error.exception.code,403)
        with self.assertRaises(HTTPError) as error:
            request("/login",{"username":"x"*20000,"password":"x"})
        self.assertEqual(error.exception.code,400)
        with self.assertRaises(HTTPError) as error:
            request("/preview",dict(large_brief,component_blocks=large_blocks+[large_blocks[0]]),token)
        self.assertEqual(error.exception.code,400)
        self.assertIn("index.html",[row["path"] for row in request("/source/list",brief,token)])
        self.assertIn("Coffee",request("/source/read",{"brief":brief,"path":"index.html"},token)["content"])
        for path in ("../forge_web.py","requests.db"):
            with self.assertRaises(HTTPError) as error:
                request("/source/read",{"brief":brief,"path":path},token)
            self.assertEqual(error.exception.code,404)
        with self.assertRaises(HTTPError) as error:
            request("/source/list",brief)
        self.assertEqual(error.exception.code,403)
        import base64,io,zipfile
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(request("/generate",brief,token)["zip"]))) as archive:
            self.assertIn("server.py",archive.namelist())
            self.assertIsNone(archive.testzip())
        request("/collections/add",{"collection":"Favorites","resource_id":1,"sha":"a"*40},token)
        self.assertEqual(len(request("/collections",token=token)),1)
        for _ in range(9):
            with self.assertRaises(HTTPError) as error:
                request("/login",{"username":"admin","password":"incorrect"})
            self.assertEqual(error.exception.code,403)
        with self.assertRaises(HTTPError) as error:
            request("/login",{"username":"admin","password":"incorrect"})
        self.assertEqual(error.exception.code,429)
        request("/logout",{},token)
        with self.assertRaises(HTTPError):
            request("/resources",token=token)
