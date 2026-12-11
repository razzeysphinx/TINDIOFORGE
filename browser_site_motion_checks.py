
"""Render every integrated Canvas mode in an extracted independent site."""
import tempfile,subprocess,sys,socket,time,zipfile,io
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
from forge_registry import Registry
from forge_service import ForgeService
from forge_media import Media
from forge_assembly import export_assembled
from forge_site_motion import MODES
from test_forge_media import image_fixture

def main():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
        registry=Registry(":memory:")
        service=ForgeService(registry)
        service.auth.create_account("owner","long-password-1")
        t=service.auth.login("owner","long-password-1")
        ids=[Media(service).upload(t,n,n,image_fixture(),True)["id"] for n in ("One","Two")]
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        for mode in sorted(MODES):
            out=Path(tmp)/mode
            brief=dict(name="Demo",industry="retail",description="",items=["Item"],canvas_motion=dict(mode=mode,title="Motion",asset_ids=ids,intensity=60,progress=50,duration=1200))
            with zipfile.ZipFile(io.BytesIO(export_assembled(service,t,brief))) as z:
                z.extractall(out)
            server=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=out,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                base="http://127.0.0.1:"+str(port)
                for _ in range(50):
                    try:
                        with urlopen(base,timeout=1):
                            break
                    except OSError:
                        time.sleep(.1)
                page.goto(base)
                expect(page.locator(".forge-site-motion")).to_have_attribute("data-ready","true")
                canvas=page.locator(".forge-site-motion canvas")
                expect(canvas).to_be_visible()
                assert canvas.evaluate("c=>c.toDataURL().length")>1000
                page.get_by_role("button",name="Play effect once").click()
                expect(page.get_by_label("Effect progress")).to_have_value("100")
            finally:
                server.terminate()
                server.wait(timeout=5)
        assert not errors,errors
        browser.close()
        registry.close()
if __name__=="__main__":
    main()
