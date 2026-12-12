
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
from test_forge_site_motion import OBJ_FIXTURE,gltf_fixture
from test_forge_media import image_fixture
from forge_media import SIGNATURE,chunk
import base64,struct,zlib

def fixture(rgb):
    raw=SIGNATURE+chunk(b"IHDR",struct.pack(">IIBBBBB",2,2,8,2,0,0,0))+chunk(b"IDAT",zlib.compress((b"\x00"+bytes(rgb)*2)*2))+chunk(b"IEND",b"")
    return base64.b64encode(raw).decode()

def main():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
        registry=Registry(":memory:")
        service=ForgeService(registry)
        service.auth.create_account("owner","long-password-1")
        t=service.auth.login("owner","long-password-1")
        ids=[Media(service).upload(t,n,n,fixture(rgb),True)["id"] for n,rgb in (("One",(255,0,0)),("Two",(0,0,255)))]
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        browser=p.chromium.launch(args=["--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        rendered=set()
        for mode in sorted(MODES):
            out=Path(tmp)/mode
            brief=dict(name="Demo",industry="retail",description="",items=["Item"],canvas_motion=dict(mode=mode,title="Motion",asset_ids=ids,intensity=60,progress=50,duration=1200))
            if mode=="obj-mesh-viewer":
                brief["canvas_motion"].update(asset_ids=[],obj=OBJ_FIXTURE,description="Fixture tetrahedron",authorized=True)
            if mode=="gltf-mesh-viewer":
                brief["canvas_motion"].update(asset_ids=[],format="glb",model=base64.b64encode(gltf_fixture()).decode(),description="Fixture tetrahedron",authorized=True)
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
                if mode in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"}:
                    expect(page.locator(".forge-site-motion")).to_have_attribute("data-renderer","webgl")
                initial=canvas.evaluate("c=>c.toDataURL()")
                if mode in {"obj-mesh-viewer","gltf-mesh-viewer"}:
                    expect(page.locator(".forge-site-motion")).to_have_attribute("data-renderer","webgl-mesh")
                    expect(page.get_by_text("Fixture tetrahedron",exact=True)).to_be_visible()
                    page.get_by_label("Viewer zoom").press("End")
                    assert canvas.evaluate("c=>c.toDataURL()")!=initial
                    before_color=canvas.evaluate("c=>c.toDataURL()")
                    page.get_by_label("Model surface color").select_option("sand")
                    assert canvas.evaluate("c=>c.toDataURL()")!=before_color
                    before_light=canvas.evaluate("c=>c.toDataURL()")
                    page.get_by_label("Model light direction").select_option("side")
                    assert canvas.evaluate("c=>c.toDataURL()")!=before_light
                    before_ambient=canvas.evaluate("c=>c.toDataURL()")
                    page.get_by_label("Ambient light").press("End")
                    assert canvas.evaluate("c=>c.toDataURL()")!=before_ambient
                if mode=="product-carousel-3d":
                    page.get_by_role("button",name="Next product image").click()
                    expect(page.get_by_label("Image panel")).to_have_value("1")
                    assert canvas.evaluate("c=>c.toDataURL()")!=initial
                    page.get_by_role("button",name="Previous product image").click()
                    expect(page.get_by_label("Image panel")).to_have_value("0")
                    page.get_by_label("Viewer zoom").press("End")
                    expect(page.get_by_label("Viewer zoom")).to_have_value("130")
                    assert canvas.evaluate("c=>c.toDataURL()")!=initial
                assert len(initial)>1000
                rendered.add(initial)
                page.get_by_role("button",name="Play effect once").click()
                expect(page.get_by_label("Effect progress")).to_have_value("100")
                if mode in {"before-after-hero","particle-portrait","exploded-view","dither-explosion","textured-cube","obj-mesh-viewer","gltf-mesh-viewer"}:
                    assert canvas.evaluate("c=>c.toDataURL()")!=initial,mode
                if mode in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"}:
                    fallback=browser.new_page(reduced_motion="reduce")
                    fallback.add_init_script("""const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(kind,...args){return kind==='webgl'?null:original.call(this,kind,...args)};""")
                    fallback.goto(base)
                    expect(fallback.locator(".forge-site-motion")).to_have_attribute("data-renderer","canvas2d")
                    expect(fallback.locator(".forge-motion-source img").first).to_be_visible()
                    if mode=="product-carousel-3d":
                        fallback_canvas=fallback.locator(".forge-site-motion canvas")
                        original=fallback_canvas.evaluate("c=>c.toDataURL()")
                        fallback.get_by_role("button",name="Next product image").click()
                        assert fallback_canvas.evaluate("c=>c.toDataURL()")!=original
                    fallback.get_by_role("button",name="Play effect once").click()
                    expect(fallback.get_by_label("Effect progress")).to_have_value("100")
                    fallback.close()
                if mode in {"obj-mesh-viewer","gltf-mesh-viewer"}:
                    fallback=browser.new_page(reduced_motion="reduce")
                    fallback.add_init_script("""const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(kind,...args){return kind==='webgl'?null:original.call(this,kind,...args)};""")
                    fallback.goto(base)
                    expect(fallback.locator(".forge-site-motion")).to_have_attribute("data-renderer","canvas2d-mesh")
                    expect(fallback.get_by_text("Fixture tetrahedron",exact=True)).to_be_visible()
                    before=fallback.locator("canvas").evaluate("c=>c.toDataURL()")
                    fallback.get_by_label("Effect progress").press("End")
                    assert fallback.locator("canvas").evaluate("c=>c.toDataURL()")!=before
                    before=fallback.locator("canvas").evaluate("c=>c.toDataURL()")
                    fallback.get_by_label("Model surface color").select_option("rose")
                    assert fallback.locator("canvas").evaluate("c=>c.toDataURL()")!=before
                    fallback.close()
            finally:
                server.terminate()
                server.wait(timeout=5)
        assert len(rendered)>=8,len(rendered)
        assert not errors,errors
        browser.close()
        registry.close()
if __name__=="__main__":
    main()
