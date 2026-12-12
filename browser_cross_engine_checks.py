
"""Focused real Firefox/WebKit rendering and form behavior for independent sites."""
import tempfile,subprocess,sys,socket,time,zipfile,io
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
from forge_generate import export

def main():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
        for engine in (p.firefox,p.webkit):
            folder=Path(tmp)/engine.name
            folder.mkdir()
            plan=[{"key":"section:catalog","span":"quarter","tablet":"half","mobile":"half","column":"4","tablet_column":"7","mobile_column":"7","offset":"large","tablet_offset":"small","mobile_offset":"none","padding":"medium","tablet_padding":"small","mobile_padding":"none","min_height":"large","tablet_height":"medium","mobile_height":"auto","self_align":"stretch","surface":"outlined","group":"start","subgroup":"start","nested":["start:full","start:full"]},{"key":"section:information","span":"half","group":"continue","subgroup":"continue","nested":["continue","continue"]},{"key":"section:request","span":"full"},{"key":"effect","span":"full"}]
            with zipfile.ZipFile(io.BytesIO(export(name="Cross browser store",industry="retail",description="Local fixture",items=["Item"],canvas=plan,effect={"effect":"exploded-view","duration":700,"intensity":50,"color":"#16a34a","reduced":True}))) as z:
                z.extractall(folder)
            with socket.socket() as s:
                s.bind(("127.0.0.1",0))
                port=s.getsockname()[1]
            proc=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=folder,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                base="http://127.0.0.1:"+str(port)
                for _ in range(50):
                    try:
                        with urlopen(base,timeout=1):break
                    except OSError:time.sleep(.1)
                else:raise RuntimeError("Server unavailable")
                browser=engine.launch()
                for width,low,high in ((390,.38,.55),(768,.42,.55),(1280,.19,.28)):
                    page=browser.new_page(viewport={"width":width,"height":844},reduced_motion="reduce")
                    page.goto(base)
                    block=page.locator('[data-forge-block="section:catalog"]')
                    expect(block).to_be_visible()
                    expect(page.locator(".forge-canvas-deep-group")).to_have_count(2)
                    ratio=block.evaluate("""e=>e.getBoundingClientRect().width/e.parentElement.getBoundingClientRect().width""")
                    assert low<=ratio<=high,(engine.name,width,ratio)
                    start=block.evaluate("e=>getComputedStyle(e).gridColumnStart")
                    assert start==("4" if width==1280 else "7"),(engine.name,width,start)
                    assert block.evaluate("e=>getComputedStyle(e).marginTop")=={390:"0px",768:"8px",1280:"32px"}[width]
                    assert block.evaluate("e=>getComputedStyle(e).paddingTop")=={390:"0px",768:"8px",1280:"16px"}[width]
                    assert block.evaluate("e=>getComputedStyle(e).minHeight")=={390:"0px",768:"224px",1280:"320px"}[width]
                    assert block.evaluate("e=>getComputedStyle(e).alignSelf")=="stretch"
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(engine.name,width)
                    toggle=page.get_by_role("checkbox",name="Activate effect")
                    toggle.check()
                    expect(toggle).to_be_checked()
                    page.get_by_label("Name",exact=True).fill("Fixture")
                    page.get_by_role("button",name="Submit request").click()
                    expect(page.get_by_text("Request recorded:",exact=False)).to_be_visible()
                    page.close()
                browser.close()
                print(engine.name+" passed three viewport geometries, motion toggle and actual request submission",flush=True)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
if __name__=="__main__":
    main()
