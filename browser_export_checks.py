"""Real browser checks for independently generated sites; not WCAG certification."""
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from forge_generate import generate

def main():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser=p.chromium.launch()
        for industry,item in [("restaurant","Coffee"),("clinic","Consultation"),("retail","Shirt")]:
            path=Path(tmp)/industry
            path.mkdir()
            for name,content in generate(name="Example "+industry,industry=industry,description="Local business",items=[item,"Long product name "*8]).items():
                (path/name).write_text(content,encoding="utf-8")
            for width in (390,1280):
                page=browser.new_page(viewport={"width":width,"height":844})
                page.goto((path/"index.html").as_uri())
                expect(page.get_by_role("heading",level=1)).to_have_count(1)
                expect(page.get_by_role("main")).to_be_visible()
                expect(page.get_by_label("Name",exact=True)).to_be_visible()
                expect(page.get_by_label("Item",exact=True)).to_be_visible()
                assert page.evaluate("document.documentElement.lang")=="en"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                fields={"restaurant":["date","time","party"],"clinic":["date","time"],"retail":["quantity"]}[industry]
                expected=["name","item",*fields,"BUTTON"]
                visited=[]
                # Chromium native date/time controls may have multiple internal
                # keyboard stops. Verify each distinct control in DOM order.
                for _ in range(25):
                    page.keyboard.press("Tab")
                    active=page.evaluate("document.activeElement.name || document.activeElement.tagName")
                    if not visited or active!=visited[-1]:
                        visited.append(active)
                    if active=="BUTTON":
                        break
                assert visited==expected,visited
                expect(page.get_by_role("button",name="Submit request")).to_be_focused()
                assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle")!="none"
                page.close()
        for layout in ("editorial-duet","service-workbench","catalog-workshop","reading-atlas","project-spread","appointment-studio","community-hall","training-campus","reference-spread","request-atrium"):
            folder=Path(tmp)/layout
            folder.mkdir()
            files=generate("Layout fixture","clinic","A real description",["Consultation","Long service name "*8],layout=layout,pages=[dict(slug="details",title="Details",body="Actual details")])
            for name,content in files.items():
                (folder/name).write_text(content,encoding="utf-8")
            for width in (390,768,1280):
                page=browser.new_page(viewport={"width":width,"height":844})
                page.goto((folder/"index.html").as_uri())
                expect(page.get_by_role("heading",level=1)).to_have_text("Layout fixture")
                expect(page.get_by_role("button",name="Submit request")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(layout,width)
                if layout=="editorial-duet":
                    assert page.locator("header").evaluate("e=>getComputedStyle(e).display")==("grid" if width>=900 else "block")
                if layout=="service-workbench":
                    assert page.locator("main").evaluate("e=>getComputedStyle(e).display")==("grid" if width>=900 else "block")
                page.get_by_role("link",name="Details",exact=True).click()
                expect(page.get_by_role("heading",level=1)).to_have_text("Details")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(layout,width,"secondary")
                page.close()
        browser.close()
    print("Three industries: desktop/mobile, accessible names, keyboard navigation and overflow checks passed")

if __name__=="__main__":
    main()
