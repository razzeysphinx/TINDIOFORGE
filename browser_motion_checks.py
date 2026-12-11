"""Chromium verifies all original studies render and interactive toggles work."""
from playwright.sync_api import sync_playwright,expect
from forge_motion import catalog,preview

def main():
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for item in catalog():
            for width in (390,1280):
                page=browser.new_page(viewport={"width":width,"height":700},reduced_motion="reduce")
                page.set_content(preview({"effect":item["id"],"reduced":True})["html"])
                expect(page.get_by_role("heading",name=item["name"])).to_be_visible()
                stage=page.locator(".fx-stage")
                expect(stage).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                toggle=page.get_by_role("checkbox",name="Activate effect")
                if toggle.count():
                    toggle.check()
                    expect(toggle).to_be_checked()
                elif item["id"]=="image-accordion":
                    page.get_by_text("Forest",exact=True).click()
                    expect(page.get_by_text("Emerald color study")).to_be_visible()
                else:
                    page.get_by_role("button").focus()
                    expect(page.get_by_role("button")).to_be_focused()
                page.close()
        browser.close()
    print("Ten motion studies verified at desktop/mobile widths with reduced-motion controls")

if __name__=="__main__":
    main()
