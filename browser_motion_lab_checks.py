"""Actual Canvas rendering, local upload and offline export verification."""
import tempfile,subprocess,sys,time,socket
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect

EFFECTS=["exploded-view","before-after-hero","liquid-distortion","venom-button","spiral-gallery","particle-portrait","image-accordion","ascii-animation","3d-parallax","dither-explosion"]
def main():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        with socket.socket() as s:
            s.bind(("127.0.0.1",0))
            port=s.getsockname()[1]
        server=subprocess.Popen([sys.executable,"forge_web.py","--db",str(Path(tmp)/"forge.db"),"--port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            base="http://127.0.0.1:"+str(port)
            for _ in range(50):
                try:
                    with urlopen(base+"/health",timeout=1):
                        break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError("Server not ready")
            browser=p.chromium.launch()
            page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True,reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(base+"/motion-lab")
            expect(page.get_by_role("heading",name="Image-powered effects")).to_be_visible()
            images=set()
            for effect in EFFECTS:
                page.locator("#effect").select_option(effect)
                images.add(page.locator("#stage").evaluate("c=>c.toDataURL()"))
            assert len(images)==10,"Expected distinct rendered effects"
            page.locator("#effect").select_option("before-after-hero")
            first=page.locator("#stage").evaluate("c=>c.toDataURL()")
            page.locator("#progress").evaluate("(e)=>{e.value=90;e.dispatchEvent(new Event('input'))}")
            assert page.locator("#stage").evaluate("c=>c.toDataURL()")!=first
            # Create an original local PNG fixture using Chromium itself.
            png=page.evaluate("""()=>{const c=document.createElement('canvas');c.width=40;c.height=40;const g=c.getContext('2d');g.fillStyle='#ff0000';g.fillRect(0,0,40,40);return c.toDataURL().split(',')[1]}""")
            import base64
            page.locator("#images").set_input_files({"name":"fixture.png","mimeType":"image/png","buffer":base64.b64decode(png)})
            expect(page.locator("#media-status")).to_contain_text("1 local image")
            page.locator("#effect").select_option("particle-portrait")
            with page.expect_download() as event:
                page.get_by_role("button",name="Export offline HTML").click()
            output=Path(tmp)/"motion.html"
            event.value.save_as(output)
            assert "data:image/png;base64," in output.read_text()
            offline=browser.new_page(viewport={"width":1280,"height":844},offline=True)
            offline.on("pageerror",lambda e:errors.append(str(e)))
            offline.goto(output.as_uri())
            expect(offline.locator("#media-status")).to_contain_text("1 embedded local image")
            expect(offline.locator("#effect")).to_have_value("particle-portrait")
            prior=offline.locator("#stage").evaluate("c=>c.toDataURL()")
            offline.locator("#progress").evaluate("(e)=>{e.value=10;e.dispatchEvent(new Event('input'))}")
            assert offline.locator("#stage").evaluate("c=>c.toDataURL()")!=prior
            assert not errors,errors
            browser.close()
        finally:
            server.terminate()
            server.wait(timeout=5)
if __name__=="__main__":
    main()
