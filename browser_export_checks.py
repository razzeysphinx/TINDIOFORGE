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
                page.keyboard.press("Tab")
                expect(page.get_by_label("Name",exact=True)).to_be_focused()
                page.keyboard.press("Tab")
                expect(page.get_by_label("Item",exact=True)).to_be_focused()
                fields={"restaurant":["Requested date","Requested time","Party size"],"clinic":["Requested date","Requested time"],"retail":["Quantity"]}[industry]
                for field in fields:
                    page.keyboard.press("Tab")
                    expect(page.get_by_label(field,exact=True)).to_be_focused()
                page.keyboard.press("Tab")
                expect(page.get_by_role("button",name="Submit request")).to_be_focused()
                assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle")!="none"
                page.close()
        browser.close()
    print("Three industries: desktop/mobile, accessible names, keyboard navigation and overflow checks passed")

if __name__=="__main__":
    main()
