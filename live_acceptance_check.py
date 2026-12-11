"""Real HTTP end-to-end MVP acceptance, live pinned source and independent business exports."""
import base64,datetime as dt,io,json,socket,subprocess,sys,tempfile,threading,time,zipfile
from pathlib import Path
from http.server import HTTPServer
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from urllib.error import HTTPError
from forge_registry import Registry
from forge_service import ForgeService
from forge_web import handler

REPO="mdn/learning-area"
OLD="d55e1c2e3ff401519811b64e5b2a7d3643b43d0f"
SOURCE="accessibility/html/dino-info.html"

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]

def main():
    with tempfile.TemporaryDirectory() as tmp:
        ready=threading.Event()
        state={}
        def run():
            r=Registry(Path(tmp)/"forge.db")
            try:
                service=ForgeService(r)
                service.auth.create_account("acceptance","long-password-1","admin")
                with HTTPServer(("127.0.0.1",0),handler(service)) as server:
                    state["server"]=server
                    ready.set()
                    server.serve_forever()
            finally:
                r.close()
        thread=threading.Thread(target=run,daemon=True)
        thread.start()
        assert ready.wait(5)
        server=state["server"]
        base="http://127.0.0.1:"+str(server.server_port)
        token=None
        def request(path,data=None):
            headers={"Content-Type":"application/json"}
            if token:
                headers["Authorization"]="Bearer "+token
            with urlopen(Request(base+path,data=None if data is None else json.dumps(data).encode(),headers=headers),timeout=35) as response:
                return json.load(response)
        try:
            token=request("/login",{"username":"acceptance","password":"long-password-1"})["token"]
            rid=request("/resources",dict(name=REPO,category="accessibility example",sha=OLD,license="CC0-1.0"))["id"]
            assert request("/resources",dict(name=REPO,category="accessibility example",sha=OLD,license="CC0-1.0"))["id"]==rid
            request("/review",dict(resource_id=rid,sha=OLD,license_class="commercial-reuse",license_evidence="Pinned CC0 root LICENSE blob 670154e3538863b2d9891fd5483160fbdfc89164",security_evidence="Pinned HTML body inspected; simple descriptive paragraph; no active content",test_evidence="Pinned parser and integration tests; disposable acceptance only",approve=True))
            request("/versions/activate",{"resource_id":rid,"sha":OLD})
            imported=request("/upstream/import",dict(resource_id=rid,sha=OLD,path=SOURCE,evidence="Pinned source blob 64ba63e8373904a4e1b85bad585432a70745c9aa, same inspected CC0 paragraph"))
            assert "Tyrannosaurus Rex" in request("/upstream/preview",{"fragment_id":imported["id"]})["html"]
            current=request("/discover",dict(name=REPO,category="accessibility example"))
            assert current["id"]==rid and current["sha"]!=OLD and current["new_version"]
            assert current["status"]=="quarantined"
            assert request("/discover",dict(name=REPO,category="accessibility example"))["new_version"] is False
            rows=request("/catalog?q=learning-area")
            assert any(r["sha"]==OLD and r["status"]=="approved" for r in rows)
            assert request("/versions/manifest",{"resource_id":rid,"sha":OLD})["active_sha"]==OLD
            for industry,item in (("restaurant","Coffee"),("clinic","Consultation"),("retail","Shirt")):
                rec=request("/recommend",{"industry":industry})
                assert imported["id"] in [c["id"] for c in rec["components"]]
                settings={"stock":{item:5}} if industry=="retail" else {"slot_capacity":4}
                brief=dict(name="Acceptance "+industry,industry=industry,description="Disposable fixture",items=[item],fragment_ids=[imported["id"]],layout=rec["layout"],business_settings=settings)
                saved=request("/projects/save",{"brief":brief})
                assert saved["revision"]==1
                assert "Tyrannosaurus Rex" in request("/preview",brief)["html"]
                qa=request("/quality",brief)
                assert qa["passed"]==qa["total"],qa
                path=Path(tmp)/industry
                path.mkdir()
                with zipfile.ZipFile(io.BytesIO(base64.b64decode(request("/generate",brief)["zip"]))) as z:
                    assert {"DESIGN.md","THIRD_PARTY.json","QUALITY.json","server.py","forge_business.py"}.issubset(z.namelist())
                    assert OLD in z.read("THIRD_PARTY.json").decode()
                    z.extractall(path)
                port=free_port()
                process=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=path,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    local="http://127.0.0.1:"+str(port)
                    for _ in range(50):
                        try:
                            with urlopen(local,timeout=1) as response:
                                assert item in response.read().decode()
                            break
                        except OSError:
                            time.sleep(.1)
                    else:
                        raise RuntimeError("Independent server did not start")
                    fields={"quantity":"2"} if industry=="retail" else {"date":(dt.date.today()+dt.timedelta(days=1)).isoformat(),"time":"10:30"}
                    if industry=="restaurant":
                        fields["party"]="2"
                    with urlopen(Request(local+"/request",data=urlencode({"name":"Fixture customer","item":item,**fields}).encode(),headers={"Origin":local}),timeout=5) as response:
                        assert response.status==201
                    subprocess.check_call([sys.executable,"server.py","--set-status","1","accepted"],cwd=path)
                    inbox=json.loads(subprocess.check_output([sys.executable,"server.py","--list-requests"],cwd=path))
                    assert inbox[0]["status"]=="accepted"
                finally:
                    process.terminate()
                    process.wait(timeout=5)
            request("/review",dict(resource_id=rid,sha=OLD,license_class="unknown",license_evidence="Fixture revoke",security_evidence="Fixture revoke",test_evidence="Fixture revoke",approve=False))
            try:
                request("/upstream/preview",{"fragment_id":imported["id"]})
                raise AssertionError("Revoked preview allowed")
            except HTTPError as error:
                assert error.code==403
            request("/logout",{})
            print("Live HTTP registry, reviewed source, real upstream update preservation, three independent business exports, static QA and revocation verified")
        finally:
            server.shutdown()
            thread.join(timeout=5)
if __name__=="__main__":
    main()
