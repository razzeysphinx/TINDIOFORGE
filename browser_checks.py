"""Real Chromium smoke checks; run with python browser_checks.py."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect
from forge_registry import Registry
from forge_service import ForgeService
from forge_upstream import Upstream
from test_forge_upstream import blob
import zipfile

def main():
    with tempfile.TemporaryDirectory() as tmp:
        db=str(Path(tmp)/"forge.db")
        registry=Registry(db)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        sha="a"*40
        rid=service.register(token,"fixture/components","restaurant",sha,"MIT")
        service.review(token,rid,sha,"commercial-reuse","Fixture only","Static HTML","Unit tests",True)
        def reader(path):
            if "/license?" in path:
                return dict(blob("Fixture MIT license","LICENSE"),license={"spdx_id":"MIT"})
            return blob("<article><h2>Fixture component</h2></article>","card.html")
        fragment=Upstream(service).import_fragment(token,rid,sha,"card.html","Synthetic browser fixture only",reader=reader)
        service.auth.logout(token)
        registry.close()
        server=subprocess.Popen([sys.executable,"forge_web.py","--db",db,"--port","18765"])
        try:
            for _ in range(50):
                try:
                    with urlopen("http://127.0.0.1:18765/health",timeout=1):
                        break
                except OSError:
                    time.sleep(.1)
            with sync_playwright() as p:
                browser=p.chromium.launch()
                for width in (1280,390):
                    page=browser.new_page(viewport={"width":width,"height":844},accept_downloads=True)
                    errors=[]
                    page.on("pageerror",lambda error:errors.append(str(error)))
                    page.goto("http://127.0.0.1:18765")
                    page.locator('#login [name=username]').fill("admin")
                    page.locator('#login [name=password]').fill("long-password-1")
                    page.get_by_role("button",name="Sign in").click()
                    expect(page.locator("#workspace")).to_be_visible()
                    expect(page.locator("#upstream-list option")).to_have_count(2)
                    page.locator("#upstream-list").select_option(str(fragment["id"]))
                    page.get_by_role("button",name="Preview upstream HTML").click()
                    expect(page.frame_locator("#upstream-frame").get_by_role("heading",name="Fixture component")).to_be_visible()
                    expect(page.locator("#starter-pack option")).to_have_count(12)
                    page.locator("#starter-pack").select_option("restaurant")
                    page.get_by_role("button",name="Apply starter layout and design").click()
                    expect(page.locator('#generator [name=layout]')).to_have_value("showcase")
                    page.locator("#audit-search").fill("semantic document")
                    expect(page.locator("#audit-results li")).to_have_count(1)
                    page.locator("#audit-search").fill("")
                    page.locator('#intelligence-brief [name=text]').fill("Build a coffee shop website with FAQ")
                    page.get_by_role("button",name="Analyze requirements").click()
                    expect(page.locator("#intelligence-result")).to_contain_text("restaurant")
                    page.get_by_role("button",name="Apply reviewed plan to draft").click()
                    expect(page.locator("#message")).to_contain_text("Reviewed plan applied")
                    page.get_by_role("button",name="Recommend blueprint").click()
                    expect(page.locator("#blueprint-reason")).to_contain_text("1 compatible approved fragments")
                    page.locator("#design-font").select_option("editorial")
                    page.locator("#design-motion").select_option("fade")
                    page.locator("#design-name").fill("Design "+str(width))
                    page.get_by_role("button",name="Save design system").click()
                    expect(page.locator("#message")).to_have_text("Design system saved")
                    expect(page.locator('#generator [name=industry] option')).to_have_count(12)
                    page.locator('#generator [name=layout]').select_option("editorial")
                    page.locator("#content-information").fill("Open by request")
                    page.locator("#content-about").fill("Original local team")
                    page.get_by_role("checkbox",name="about").check()
                    page.locator("#component-type").select_option("feature-grid")
                    page.locator('#component-editor [name=title]').fill("Our features")
                    page.locator('#component-editor [name=rows]').fill("Fresh | Made to order")
                    page.get_by_role("button",name="Preview component").click()
                    expect(page.frame_locator("#component-frame").get_by_role("heading",name="Our features")).to_be_visible()
                    page.get_by_role("button",name="Add to project").click()
                    expect(page.locator("#message")).to_have_text("Project component saved")
                    page.locator("#motion-effect").select_option("exploded-view")
                    page.get_by_role("button",name="Render motion study").click()
                    expect(page.frame_locator("#motion-frame").get_by_role("heading",name="Exploded view")).to_be_visible()
                    page.get_by_role("button",name="Use effect in project").click()
                    expect(page.locator("#active-effect")).to_contain_text("exploded-view")
                    import base64
                    png=page.evaluate("""()=>{const c=document.createElement('canvas');c.width=40;c.height=40;const g=c.getContext('2d');g.fillStyle='#ff0000';g.fillRect(0,0,40,40);return c.toDataURL().split(',')[1]}""")
                    page.locator('#media-upload [name=name]').fill("Local photo "+str(width))
                    page.locator('#media-upload [name=alt]').fill("Red image fixture")
                    page.locator("#media-file").set_input_files({"name":"fixture.png","mimeType":"image/png","buffer":base64.b64decode(png)})
                    page.locator("#media-rights").check()
                    page.get_by_role("button",name="Store local image").click()
                    expect(page.locator("#message")).to_have_text("Local image stored")
                    page.locator("#media-first").select_option(label="Local photo "+str(width))
                    page.locator('#media-effect [name=title]').fill("Photo reveal")
                    page.get_by_role("button",name="Apply image effect to project").click()
                    expect(page.locator("#media-active")).to_contain_text("image-reveal")
                    page.locator("#slot-capacity").fill("8")
                    page.get_by_role("checkbox",name="Use custom block layout").check()
                    page.get_by_label("Width for Section: catalog",exact=True).select_option("half")
                    page.get_by_role("button",name="Undo layout change").click()
                    expect(page.get_by_label("Width for Section: catalog",exact=True)).to_have_value("full")
                    page.get_by_role("button",name="Redo layout change").click()
                    expect(page.get_by_label("Width for Section: catalog",exact=True)).to_have_value("half")
                    page.locator("#canvas-breakpoint").select_option("mobile")
                    expect(page.get_by_role("group",name="Visual layout map").get_by_role("button",name="Section: catalog · full",exact=True)).to_be_visible()
                    page.locator("#canvas-breakpoint").select_option("desktop")
                    page.get_by_role("group",name="Visual layout map").get_by_role("button",name="Section: catalog · half",exact=True).click()
                    page.get_by_label("group for Section: catalog",exact=True).select_option("start")
                    page.get_by_label("Width for Section: information",exact=True).select_option("half")
                    page.get_by_role("group",name="Visual layout map").get_by_role("button",name="Section: information · half",exact=True).click()
                    page.get_by_label("group for Section: information",exact=True).select_option("continue")
                    page.get_by_role("group",name="Visual layout map").get_by_role("button",name="Section: catalog · half",exact=True).click()
                    page.get_by_label("subgroup for Section: catalog",exact=True).select_option("start")
                    page.get_by_role("group",name="Visual layout map").get_by_role("button",name="Section: information · half",exact=True).click()
                    page.get_by_label("subgroup for Section: information",exact=True).select_option("continue")
                    page.get_by_role("button",name="Layout Move up Media: Photo reveal",exact=True).click()
                    page.locator('#page-editor [name=slug]').fill("about-team")
                    page.locator('#page-editor [name=title]').fill("Our team")
                    page.locator('#page-editor [name=body]').fill("A locally authored page")
                    page.locator("#page-nav-label").fill("Team link")
                    page.locator("#page-description").fill("Actual team information")
                    page.locator("#page-component-type").select_option("feature-grid")
                    page.locator("#page-component-title").fill("Team services")
                    page.locator("#page-component-rows").fill("Actual service | Details")
                    page.get_by_role("button",name="Add page component").click()
                    expect(page.locator("#page-component-list")).to_contain_text("Team services")
                    page.locator("#page-layout-enabled").check()
                    page.get_by_label("Page span for Page content",exact=True).select_option("half")
                    page.get_by_label("Page span for Team services",exact=True).select_option("half")
                    page.get_by_role("button",name="Undo page layout").click()
                    expect(page.get_by_label("Page span for Team services",exact=True)).to_have_value("full")
                    page.get_by_role("button",name="Redo page layout").click()
                    expect(page.get_by_label("Page span for Team services",exact=True)).to_have_value("half")
                    page.locator("#page-layout-viewport").select_option("mobile")
                    expect(page.get_by_role("group",name="Page layout map").get_by_role("button",name="Team services · full")).to_be_visible()
                    page.get_by_role("button",name="Save page",exact=True).click()
                    expect(page.locator("#message")).to_have_text("Page saved to current draft")
                    page.locator('#generator [name=name]').fill("Cafe "+str(width))
                    page.locator('#generator [name=items]').fill("Coffee")
                    page.get_by_role("button",name="List generated files").click()
                    expect(page.locator("#source-file")).to_have_value("index.html")
                    page.get_by_role("button",name="Inspect source").click()
                    expect(page.locator("#source-content")).to_contain_text("<!doctype html>")
                    expect(page.locator("#source-content script")).to_have_count(0)
                    page.get_by_role("button",name="Start with no default sections").click()
                    expect(page.get_by_role("checkbox",name="catalog",exact=True)).not_to_be_checked()
                    page.get_by_role("button",name="Restore default sections").click()
                    expect(page.get_by_role("checkbox",name="catalog",exact=True)).to_be_checked()
                    page.get_by_role("checkbox",name="about",exact=True).check()
                    page.get_by_label("Width for Section: catalog",exact=True).select_option("half")
                    page.get_by_label("Width for Section: information",exact=True).select_option("half")
                    page.get_by_role("group",name="Visual layout map").get_by_role("button",name="Section: catalog · half",exact=True).click()
                    page.get_by_label("group for Section: catalog",exact=True).select_option("start")
                    page.get_by_label("subgroup for Section: catalog",exact=True).select_option("start")
                    page.get_by_role("button",name="Save project").click()
                    expect(page.locator("#message")).to_have_text("Project saved")
                    page.locator('#generator [name=name]').fill("Changed")
                    page.get_by_role("button",name="Save project").click()
                    expect(page.locator("#revision-history option")).to_have_count(2)
                    page.locator("#revision-history").select_option("1")
                    page.get_by_role("button",name="Restore revision").click()
                    expect(page.locator("#message")).to_have_text("Revision restored")
                    expect(page.locator('#generator [name=name]')).to_have_value("Cafe "+str(width))
                    page.locator("#copy-project-name").fill("Copy "+str(width))
                    page.get_by_role("button",name="Duplicate saved project").click()
                    expect(page.locator("#message")).to_have_text("Saved project duplicated")
                    expect(page.locator('#generator [name=name]')).to_have_value("Copy "+str(width))
                    expect(page.locator("#revision-history option")).to_have_count(1)
                    page.get_by_text("Project archive",exact=True).click()
                    page.get_by_role("button",name="Archive saved project").click()
                    expect(page.locator("#message")).to_have_text("Saved project archived; revisions preserved")
                    expect(page.locator("#archived-projects option")).to_have_text("Copy "+str(width))
                    page.get_by_role("button",name="Restore archived project").click()
                    expect(page.locator("#message")).to_have_text("Archived project restored to saved projects")
                    expect(page.locator("#archived-projects option")).to_have_count(0)
                    page.locator("#saved-projects").select_option(label="Cafe "+str(width))
                    expect(page.locator('#generator [name=name]')).to_have_value("Cafe "+str(width))
                    page.get_by_role("button",name="Preview website").click()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Cafe "+str(width))).to_be_visible()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Fixture component")).to_be_visible()
                    for viewport,label in ((390,"Mobile 390"),(768,"Tablet 768"),(1280,"Desktop 1280")):
                        page.get_by_role("button",name=label,exact=True).click()
                        expect(page.get_by_role("button",name=label,exact=True)).to_have_attribute("aria-pressed","true")
                        assert page.locator("#preview").evaluate("e=>e.clientWidth")==viewport
                        assert page.frame_locator("#preview").locator("html").evaluate("e=>window.innerWidth")==viewport
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.get_by_role("button",name="Full width",exact=True).click()
                    expect(page.frame_locator("#preview").get_by_text("Original local team")).to_be_visible()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Our features")).to_be_visible()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Exploded view")).to_be_visible()
                    expect(page.locator("#slot-capacity")).to_have_value("8")
                    expect(page.get_by_role("checkbox",name="Use custom block layout")).to_be_checked()
                    expect(page.get_by_label("Width for Section: catalog",exact=True)).to_have_value("half")
                    expect(page.frame_locator("#preview").locator("main.forge-canvas")).to_be_visible()
                    expect(page.frame_locator("#preview").locator(".forge-canvas-subgroup")).to_be_visible()
                    photo=page.frame_locator("#preview").get_by_role("img",name="Red image fixture")
                    page.frame_locator("#preview").get_by_role("checkbox",name="Reveal image").check()
                    expect(photo).to_be_visible()
                    assert photo.evaluate("e=>e.complete && e.naturalWidth>0")
                    page.locator("#preview-page").select_option("about-team.html")
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Our team")).to_be_visible()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Team services")).to_be_visible()
                    expect(page.frame_locator("#preview").locator("main.forge-canvas")).to_be_visible()
                    page.locator("#preview-page").select_option("index.html")
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Cafe "+str(width))).to_be_visible()
                    page.get_by_role("button",name="Move up request").click()
                    page.get_by_role("checkbox",name="information").uncheck()
                    page.get_by_role("button",name="Preview website").click()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Opening hours")).to_have_count(0)
                    with page.expect_download() as download:
                        page.get_by_role("button",name="Export ZIP").click()
                    assert download.value.suggested_filename=="forge-project.zip"
                    with zipfile.ZipFile(download.value.path()) as archive:
                        assert "Fixture component" in archive.read("index.html").decode()
                        assert "THIRD_PARTY.json" in archive.namelist()
                        assert "Georgia,serif" in archive.read("tokens.json").decode()
                        assert "COMPONENTS.json" in archive.namelist()
                        assert "motion.json" in archive.namelist()
                        assert "MEDIA.json" in archive.namelist()
                        assert "LAYOUT.json" in archive.namelist()
                        assert "data:image/png;base64," in archive.read("index.html").decode()
                        assert "about-team.html" in archive.namelist()
                        assert '"slot_capacity": 8' in archive.read("project.json").decode()
                        output=Path(tmp)/("export-"+str(width))
                        archive.extractall(output)
                    # Run the actual exported server and check the embedded image under its own CSP.
                    import socket
                    with socket.socket() as sock:
                        sock.bind(("127.0.0.1",0))
                        port=sock.getsockname()[1]
                    exported=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=output)
                    try:
                        base="http://127.0.0.1:"+str(port)
                        for _ in range(50):
                            try:
                                with urlopen(base,timeout=1):
                                    break
                            except OSError:
                                time.sleep(.1)
                        else:
                            raise RuntimeError("Export server not ready")
                        standalone=browser.new_page(viewport={"width":width,"height":844})
                        standalone.goto(base)
                        assert standalone.locator("main.forge-canvas").evaluate("e=>getComputedStyle(e).display")== "grid"
                        block=standalone.locator('[data-forge-block="section:catalog"]')
                        span=block.evaluate("e=>getComputedStyle(e).gridColumnStart")
                        assert span==("span 12" if width==390 else "span 6"),span
                        ratio=block.evaluate("""e=>{const p=e.parentElement,s=getComputedStyle(p);return e.getBoundingClientRect().width/(p.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight))}""")
                        assert (0.95<=ratio<=1.05 if width==390 else 0.42<=ratio<=0.55),ratio
                        standalone.get_by_role("checkbox",name="Reveal image").check()
                        img=standalone.get_by_role("img",name="Red image fixture")
                        expect(img).to_be_visible()
                        assert img.evaluate("e=>e.complete && e.naturalWidth>0")
                        standalone.close()
                    finally:
                        exported.terminate()
                        exported.wait(timeout=5)
                    # Revoke the selected version, verify it is preserved until explicitly removed, then re-approve for the next viewport.
                    review=page.locator("#review")
                    review.locator("[name=resource_id]").fill(str(rid))
                    review.locator("[name=sha]").fill(sha)
                    for field in ("license_evidence","security_evidence","test_evidence"):
                        review.locator("[name="+field+"]").fill("Browser revocation regression")
                    review.locator("[name=approve]").select_option("false")
                    review.get_by_role("button",name="Record decision").click()
                    expect(page.locator("#fragment-warning")).to_contain_text("1 unavailable")
                    assert page.locator("#project-fragments").evaluate("s=>Array.from(s.selectedOptions,o=>Number(o.value))")==[fragment["id"]]
                    page.get_by_role("button",name="Remove unavailable components").click()
                    expect(page.locator("#fragment-warning")).to_have_text("")
                    assert page.locator("#project-fragments").evaluate("s=>s.selectedOptions.length")==0
                    review.locator("[name=resource_id]").fill(str(rid))
                    review.locator("[name=sha]").fill(sha)
                    for field in ("license_evidence","security_evidence","test_evidence"):
                        review.locator("[name="+field+"]").fill("Browser fixture approval")
                    review.locator("[name=approve]").select_option("true")
                    review.get_by_role("button",name="Record decision").click()
                    expect(page.locator("#upstream-list option")).to_have_count(2)
                    page.get_by_role("button",name="Sign out").click()
                    expect(page.locator("#signin")).to_be_visible()
                    assert not errors,errors
                    page.close()
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=10)

if __name__=="__main__":
    main()
