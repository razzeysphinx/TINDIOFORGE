
"""Build official pinned React and Vue adapters and exercise actual independently served output."""
import tempfile,subprocess,sys,socket,time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
from forge_generate import generate
from forge_framework import adapt
def main():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
        browser=p.chromium.launch()
        for target in ("react","vue"):
            folder=Path(tmp)/target
            folder.mkdir()
            files=adapt(generate("Cafe","restaurant","Local coffee",["Coffee"],pages=[{"slug":"team","title":"Team","body":"Actual team"}]),target)
            for name,content in files.items():
                path=folder/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(content,encoding="utf-8")
            subprocess.check_call(["npm","install","--ignore-scripts","--no-audit","--no-fund"],cwd=folder/"framework",timeout=120)
            subprocess.check_call(["npm","run","build"],cwd=folder/"framework",timeout=30)
            with socket.socket() as s:
                s.bind(("127.0.0.1",0))
                port=s.getsockname()[1]
            server=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=folder/"framework-site",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                base="http://127.0.0.1:"+str(port)
                for _ in range(50):
                    try:
                        with urlopen(base,timeout=1):break
                    except OSError:time.sleep(.1)
                page=browser.new_page(viewport={"width":390,"height":844})
                page.goto(base)
                expect(page.get_by_role("heading",name="Cafe",exact=True)).to_be_visible()
                page.get_by_role("link",name="Team",exact=True).click()
                expect(page.get_by_role("heading",name="Team",exact=True)).to_be_visible()
                page.get_by_role("link",name="Home",exact=True).click()
                page.get_by_label("Name",exact=True).fill("Fixture")
                page.get_by_label("Requested date").fill((__import__("datetime").date.today()+__import__("datetime").timedelta(days=1)).isoformat())
                page.get_by_label("Requested time").fill("10:00")
                page.get_by_role("button",name="Submit request").click()
                expect(page.get_by_text("Request recorded:",exact=False)).to_be_visible()
                page.close()
            finally:
                server.terminate()
                server.wait(timeout=5)
        browser.close()
if __name__=="__main__":
    main()
