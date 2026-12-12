
"""Build official pinned React and Vue adapters and exercise actual independently served output."""
import tempfile,subprocess,sys,socket,time,json,hashlib
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
from forge_generate import generate
from forge_framework import adapt
from test_forge_application import CONFIG
def main():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
        browser=p.chromium.launch()
        scenarios=[(target,False) for target in ("react","vue","tailwind","next","react-client","vue-client","next-client")]+[(target,True) for target in ("react-client","vue-client","next-client")]
        for target,booking in scenarios:
            folder=Path(tmp)/(target+("-booking" if booking else ""))
            folder.mkdir()
            interactive=target in ("react-client","vue-client","next-client")
            is_cart=(target=="vue" or interactive) and not booking
            config={"currency":"PHP","variants":[{"sku":"red","item":"Coffee","label":"Red bag","price_minor":49900,"stock":5}]} if is_cart else None
            settings={"slot_capacity":4,"slot_minutes":30,"service_minutes":{"Assessment":45},"providers":{"Provider A":{"capacity":2,"services":["Assessment"]},"Provider B":{"capacity":2,"services":["Follow-up"]}},"hours":{"weekly":{day:[["09:00","17:00"]] for day in ("mon","tue","wed","thu","fri","sat","sun")},"provider_weekly":{"Provider B":{day:[["10:00","15:00"]] for day in ("mon","tue","wed","thu","fri","sat","sun")}},"step":15}} if booking else None
            files=adapt(generate("Cafe","clinic" if booking else "retail" if is_cart else "restaurant","Local coffee",["Assessment","Follow-up"] if booking else ["Coffee"],pages=[{"slug":"team","title":"Team","body":"Actual team"}],commerce=config,business_settings=settings,application=dict(CONFIG,tiers=[{"item":"Coffee","minimum_quantity":3,"price_minor":11000}],extra_addons=[{"id":"delivery","label":"Delivery option","price_minor":5000,"minimum_quantity":2}],addon=dict(CONFIG["addon"],minimum_quantity=2,billing="per-unit" if interactive else "fixed")) if not booking else None),target)
            for name,content in files.items():
                path=folder/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(content,encoding="utf-8")
            subprocess.check_call(["npm","install","--ignore-scripts","--no-audit","--no-fund"],cwd=folder/"framework",timeout=120)
            subprocess.check_call(["npm","run","build"],cwd=folder/"framework",timeout=180)
            output=folder/"framework-site"
            manifest=json.loads((output/"DEPENDENCIES.json").read_text())
            for entry in manifest["files"]:
                self_bytes=(output/entry["path"]).read_bytes()
                assert hashlib.sha256(self_bytes).hexdigest()==entry["sha256"]
            assert (output/"FRAMEWORK_LOCK.json").is_file() and (output/"FRAMEWORK_LICENSE.txt").is_file()
            if target in ("next","next-client"):
                assert (folder/"framework/out/index.html").is_file()
                assert (output/"FRAMEWORK_REACT_LICENSE.txt").is_file()
                assert "data-forge-next-root" not in (output/"index.html").read_text()
                assert "/_next/" not in (output/"index.html").read_text()
            if target=="tailwind":
                assert ".min-w-0" in (output/"style.css").read_text()
                assert 'class="min-w-0"' in (output/"index.html").read_text()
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
                if not booking:
                    expect(page.get_by_label("Estimate item").locator('option[value="Coffee"]')).to_have_text("Coffee — PHP 125.00 / unit")
                    expect(page.get_by_text("Add-on price: PHP 25.00 per "+("unit" if interactive else "estimate")+".",exact=True)).to_be_visible()
                    expect(page.get_by_text("Coffee: 3+ units — PHP 110.00 / unit",exact=True)).to_be_visible()
                    if interactive:
                        expect(page.get_by_label("Gift wrap")).to_be_disabled()
                        expect(page.get_by_label("Delivery option",exact=True)).to_be_disabled()
                    page.get_by_label("Estimate quantity").fill("3")
                    page.get_by_label("Gift wrap").check()
                    page.get_by_label("Delivery option",exact=True).check()
                    page.get_by_role("button",name="Calculate estimate").click()
                    expect(page.get_by_text("Estimated total: PHP "+("455.00" if interactive else "405.00"),exact=True)).to_be_visible()
                    for line in ("Unit price: PHP 110.00","Items subtotal: PHP 330.00","Add-on: PHP "+("125.00" if interactive else "75.00")):
                        expect(page.get_by_text(line,exact=True)).to_be_visible()
                    expect(page.get_by_text("Delivery option: PHP 50.00",exact=True)).to_be_visible()
                    if interactive:
                        page.get_by_label("Estimate quantity").fill("1")
                        expect(page.get_by_label("Delivery option",exact=True)).to_be_disabled()
                        expect(page.get_by_label("Delivery option",exact=True)).not_to_be_checked()
                        expect(page.get_by_role("list",name="Estimate breakdown")).to_have_count(0)
                        expect(page.get_by_text("Calculate to see your estimate.",exact=True)).to_be_visible()
                        expect(page.get_by_label("Gift wrap")).to_be_disabled()
                        expect(page.get_by_label("Gift wrap")).not_to_be_checked()
                        page.get_by_role("button",name="Calculate estimate").click()
                        expect(page.get_by_text("Estimated total: PHP 125.00",exact=True)).to_be_visible()
                        expect(page.get_by_text("Add-on: PHP 0.00",exact=True)).to_be_visible()
                    else:
                        page.get_by_role("link",name="Return to website").click()
                if interactive and not booking:
                    expect(page.get_by_role("heading",name="Find a catalog item")).to_be_visible()
                    page.get_by_label("Search catalog").fill("nothing")
                    expect(page.get_by_text("0 matching items",exact=True)).to_be_visible()
                    page.get_by_label("Search catalog").fill("Coffee")
                    expect(page.get_by_text("1 matching items",exact=True)).to_be_visible()
                    page.get_by_role("button",name="Choose Coffee",exact=True).click()
                    expect(page.locator('[name="qty-red"]')).to_be_focused()
                    page.get_by_role("button",name="Clear catalog search").click()
                    expect(page.get_by_label("Search catalog")).to_have_value("")
                    assert (output/("forge-"+target+".js")).is_file()
                    nojs=browser.new_context(java_script_enabled=False)
                    fallback=nojs.new_page()
                    fallback.goto(base)
                    fallback.get_by_label("Estimate quantity").fill("3")
                    fallback.get_by_label("Gift wrap").check()
                    fallback.get_by_label("Delivery option",exact=True).check()
                    fallback.get_by_role("button",name="Calculate estimate").click()
                    expect(fallback.get_by_text("Items subtotal: PHP 330.00",exact=True)).to_be_visible()
                    expect(fallback.get_by_text("Estimated total: PHP 455.00",exact=True)).to_be_visible()
                    fallback.get_by_role("link",name="Return to website").click()
                    fallback.get_by_label("Name",exact=True).fill("Guest fixture")
                    fallback.get_by_label("Contact email").fill("guest@example.invalid")
                    fallback.locator('[name="qty-red"]').fill("1")
                    fallback.get_by_role("button",name="Submit cart request").click()
                    expect(fallback.get_by_text("PHP 499.00",exact=False)).to_be_visible()
                    nojs.close()
                if booking:
                    review=page.get_by_role("region",name="Interactive booking review")
                    expect(review).to_be_visible()
                    provider=page.locator('form[action="/request"] select[name="provider"]')
                    expect(provider).to_have_accessible_name("Provider")
                    expect(provider.locator('option[value="Provider B"]')).to_have_attribute("disabled","")
                    assert provider.locator('option[value="Provider B"]').evaluate("option=>option.disabled && option.hidden")
                    provider.select_option("Provider A")
                    expect(review).to_contain_text("45 minutes")
                    page.get_by_label("Item",exact=True).select_option("Follow-up")
                    expect(provider).to_have_value("")
                    expect(provider.locator('option[value="Provider A"]')).to_have_attribute("disabled","")
                    assert provider.locator('option[value="Provider A"]').evaluate("option=>option.disabled && option.hidden")
                    provider.select_option("Provider B")
                    expect(review).to_contain_text("30 minutes")
                    day=(__import__("datetime").date.today()+__import__("datetime").timedelta(days=1)).isoformat()
                    page.get_by_label("Requested date").fill(day)
                    page.get_by_label("Requested time").fill("10:00")
                    expect(review).to_contain_text(day)
                    expect(review).to_contain_text("10:00")
                    expect(review).to_contain_text("Provider B")
                    expect(review).to_contain_text("no booking is confirmed here")
                    expect(review).to_contain_text("Requested time fits configured hours only; availability is not checked.")
                    page.get_by_label("Requested time").fill("09:00")
                    expect(review).to_contain_text("Requested service does not fit configured provider hours.")
                    page.get_by_label("Requested time").fill("10:10")
                    expect(review).to_contain_text("15-minute booking grid")
                    page.get_by_label("Requested time").fill("16:45")
                    expect(review).to_contain_text("Requested service does not fit configured business hours.")
                    page.get_by_label("Requested time").fill("10:00")
                    page.get_by_label("Name",exact=True).fill("Booking fixture")
                    page.get_by_role("button",name="Submit request").click()
                    expect(page.get_by_text("Request recorded:",exact=False)).to_be_visible()
                    nojs=browser.new_context(java_script_enabled=False)
                    fallback=nojs.new_page()
                    fallback.goto(base)
                    fallback.get_by_label("Name",exact=True).fill("Native booking fixture")
                    fallback.get_by_label("Item",exact=True).select_option("Assessment")
                    fallback.get_by_label("Provider",exact=True).select_option("Provider A")
                    fallback.get_by_label("Requested date").fill(day)
                    fallback.get_by_label("Requested time").fill("11:00")
                    fallback.get_by_role("button",name="Submit request").click()
                    expect(fallback.get_by_text("Request recorded:",exact=False)).to_be_visible()
                    nojs.close()
                elif is_cart:
                    page.get_by_role("link",name="Sign in or create a local account").click()
                    expect(page.get_by_role("heading",name="Customer account")).to_be_visible()
                    form=page.locator('form[action="/account/register"]')
                    form.get_by_label("Username").fill("framework-user")
                    form.get_by_label("Password").fill("fixture-password-123")
                    with page.expect_response(lambda r:r.url==base+"/account/register") as submitted:
                        form.get_by_role("button",name="Create local account").click()
                    assert submitted.value.request.headers.get("origin")==base,submitted.value.request.headers.get("origin")
                    assert submitted.value.status==303,submitted.value.status
                    expect(page.get_by_text("Signed in as framework-user")).to_be_visible()
                    page.get_by_role("link",name="Return to website").click()
                    page.get_by_label("Name",exact=True).fill("Fixture")
                    page.get_by_label("Contact email").fill("fixture@example.invalid")
                    page.locator('[name="qty-red"]').fill("2")
                    if interactive:
                        estimate=page.get_by_role("region",name="Interactive cart estimate")
                        expect(estimate.get_by_role("status")).to_have_text("PHP 998.00")
                        expect(estimate.get_by_text("2 items selected",exact=True)).to_be_visible()
                        expect(estimate.get_by_text("Coffee — Red bag × 2: PHP 998.00",exact=True)).to_be_visible()
                        estimate.get_by_role("button",name="Increase Coffee — Red bag",exact=True).click()
                        expect(page.locator('[name="qty-red"]')).to_have_value("3")
                        expect(estimate.get_by_role("status")).to_have_text("PHP 1497.00")
                        estimate.get_by_role("button",name="Decrease Coffee — Red bag",exact=True).click()
                        expect(estimate.get_by_role("status")).to_have_text("PHP 998.00")
                        estimate.get_by_role("button",name="Remove Coffee — Red bag",exact=True).click()
                        expect(page.locator('[name="qty-red"]')).to_have_value("0")
                        page.locator('[name="qty-red"]').fill("101")
                        expect(estimate.get_by_role("alert")).to_contain_text("Total excludes invalid entries")
                        estimate.get_by_role("button",name="Clear cart quantities").click()
                        expect(page.locator('[name="qty-red"]')).to_have_value("0")
                        expect(estimate.get_by_role("status")).to_have_text("PHP 0.00")
                        expect(page.get_by_label("Name",exact=True)).to_have_value("Fixture")
                        page.locator('[name="qty-red"]').fill("2")
                        expect(estimate.get_by_role("status")).to_have_text("PHP 998.00")
                    page.get_by_role("button",name="Submit cart request").click()
                    expect(page.get_by_text("PHP 998.00",exact=False)).to_be_visible()
                    page.goto(base+"/account")
                    expect(page.get_by_text("Cart #2" if interactive else "Cart #1",exact=False)).to_be_visible()
                else:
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
