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
                    def visual_state():
                        return stage.evaluate("""root=>Array.from(root.querySelectorAll('*'),e=>{const s=getComputedStyle(e);return [s.transform,s.opacity,s.clipPath,s.borderRadius]})""")
                    before=visual_state()
                    toggle.check()
                    expect(toggle).to_be_checked()
                    assert visual_state()!=before,item["id"]+" has no computed visual state change"
                    assert stage.evaluate("""root=>Array.from(root.querySelectorAll('*')).every(e=>getComputedStyle(e).transitionDuration==='0s' && getComputedStyle(e).animationName==='none')"""),item["id"]+" reduced motion failed"
                elif item["id"]=="image-accordion":
                    page.get_by_text("Forest",exact=True).click()
                    expect(page.get_by_text("Emerald color study")).to_be_visible()
                else:
                    button=page.get_by_role("button")
                    before=button.evaluate("e=>getComputedStyle(e).borderRadius")
                    page.keyboard.press("Tab")
                    expect(button).to_be_focused()
                    assert button.evaluate("e=>getComputedStyle(e).borderRadius")!=before
                page.close()
        browser.close()
    print("Ten motion studies verified at desktop/mobile widths with reduced-motion controls")

if __name__=="__main__":
    main()
