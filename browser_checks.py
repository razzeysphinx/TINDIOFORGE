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

def main():
    with tempfile.TemporaryDirectory() as tmp:
        db=str(Path(tmp)/"forge.db")
        registry=Registry(db)
        ForgeService(registry).auth.create_account("admin","long-password-1","admin")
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
                    page.get_by_role("button",name="Recommend blueprint").click()
                    expect(page.locator("#blueprint-reason")).to_contain_text("Rule-based")
                    page.locator('#generator [name=name]').fill("Cafe "+str(width))
                    page.locator('#generator [name=items]').fill("Coffee")
                    page.get_by_role("button",name="Save project").click()
                    expect(page.locator("#message")).to_have_text("Project saved")
                    page.locator('#generator [name=name]').fill("Changed")
                    page.get_by_role("button",name="Save project").click()
                    expect(page.locator("#revision-history option")).to_have_count(2)
                    page.locator("#revision-history").select_option("1")
                    page.get_by_role("button",name="Restore revision").click()
                    expect(page.locator("#message")).to_have_text("Revision restored")
                    expect(page.locator('#generator [name=name]')).to_have_value("Cafe "+str(width))
                    page.get_by_role("button",name="Preview website").click()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Cafe "+str(width))).to_be_visible()
                    page.get_by_role("button",name="Move up request").click()
                    page.get_by_role("checkbox",name="information").uncheck()
                    page.get_by_role("button",name="Preview website").click()
                    expect(page.frame_locator("#preview").get_by_role("heading",name="Opening hours")).to_have_count(0)
                    with page.expect_download() as download:
                        page.get_by_role("button",name="Export ZIP").click()
                    assert download.value.suggested_filename=="forge-project.zip"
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
