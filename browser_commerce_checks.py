
"""Chromium integration: customer cart, operator acceptance/cancellation, account status isolation."""
import tempfile,subprocess,sys,socket,time,zipfile,io
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
from forge_generate import export

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]

def ready(base):
    for _ in range(50):
        try:
            with urlopen(base,timeout=1):return
        except OSError:time.sleep(.1)
    raise RuntimeError("Server unavailable")

def main():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
        config={"currency":"PHP","variants":[{"sku":"red","item":"Shirt","label":"Red","price_minor":49900,"stock":3},{"sku":"blue","item":"Shirt","label":"Blue","price_minor":59900,"stock":1}]}
        with zipfile.ZipFile(io.BytesIO(export(name="Store",industry="retail",description="",items=["Shirt"],commerce=config))) as z:
            z.extractall(tmp)
        customer_port,operator_port=free_port(),free_port()
        customer_base="http://127.0.0.1:"+str(customer_port)
        operator_base="http://127.0.0.1:"+str(operator_port)
        processes=[subprocess.Popen([sys.executable,"server.py","--port",str(customer_port)],cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL),
                   subprocess.Popen([sys.executable,"-c","import server,forge_operator; forge_operator.serve(server.ROOT,server,'fixture-operator-123',"+str(operator_port)+")"],cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)]
        try:
            ready(customer_base)
            ready(operator_base)
            browser=p.chromium.launch()
            customer=browser.new_page(viewport={"width":390,"height":844})
            operator=browser.new_page(viewport={"width":1280,"height":844})
            customer.goto(customer_base+"/account")
            form=customer.locator('form[action="/account/register"]')
            form.get_by_label("Username").fill("local-buyer")
            form.get_by_label("Password").fill("fixture-password-123")
            with customer.expect_response(lambda r:r.url==customer_base+"/account/register") as submitted:
                form.get_by_role("button",name="Create local account").click()
            assert submitted.value.status==303,submitted.value.status
            assert submitted.value.request.headers.get("origin")==customer_base
            expect(customer.get_by_text("Signed in as local-buyer")).to_be_visible()
            customer.get_by_role("link",name="Return to website").click()
            customer.get_by_label("Name",exact=True).fill("Buyer")
            customer.get_by_label("Contact email").fill("buyer@example.invalid")
            customer.locator('[name="qty-red"]').fill("2")
            customer.locator('[name="qty-blue"]').fill("1")
            customer.get_by_role("button",name="Submit cart request").click()
            expect(customer.get_by_text("PHP 1597.00",exact=False)).to_be_visible()
            customer.goto(customer_base+"/account")
            expect(customer.locator("article p")).to_contain_text("pending")
            operator.goto(operator_base)
            operator.get_by_label("Operator password").fill("fixture-operator-123")
            with operator.expect_response(lambda r:r.url==operator_base+"/login") as signed_in:
                operator.get_by_role("button",name="Sign in").click()
            assert signed_in.value.status==303,signed_in.value.status
            assert signed_in.value.request.headers.get("origin")==operator_base
            expect(operator.get_by_role("heading",name="Cart #1")).to_be_visible()
            expect(operator.get_by_text("Buyer — buyer@example.invalid — pending")).to_be_visible()
            operator.get_by_label("Filter request and cart status").select_option("accepted")
            operator.get_by_role("button",name="Apply status filter").click()
            expect(operator.get_by_role("heading",name="Cart #1")).to_have_count(0)
            operator.get_by_label("Filter request and cart status").select_option("pending")
            operator.get_by_role("button",name="Apply status filter").click()
            expect(operator.get_by_role("heading",name="Cart #1")).to_be_visible()
            operator.locator('form[action="/cart-status"] select[name="status"]').select_option("accepted")
            operator.get_by_role("button",name="Update cart 1").click()
            expect(operator.get_by_label("red available quantity")).to_have_value("1")
            expect(operator.get_by_label("blue available quantity")).to_have_value("0")
            customer.reload()
            expect(customer.get_by_text("accepted",exact=False)).to_be_visible()
            operator.locator('form[action="/cart-status"] select[name="status"]').select_option("cancelled")
            operator.get_by_role("button",name="Update cart 1").click()
            expect(operator.get_by_label("red available quantity")).to_have_value("3")
            expect(operator.get_by_label("blue available quantity")).to_have_value("1")
            operator.get_by_text("Stock history — red",exact=True).click()
            expect(operator.get_by_text("1 → 3 · released",exact=False)).to_be_visible()
            customer.reload()
            expect(customer.locator("article p")).to_contain_text("cancelled")
            expect(operator.get_by_role("heading",name="Customer directory")).to_be_visible()
            operator.get_by_role("link",name="View cart history for contact 1").click()
            expect(operator.get_by_role("heading",name="Contact cart history")).to_be_visible()
            expect(operator.get_by_role("heading",name="Cart #1")).to_be_visible()
            operator.get_by_label("Contact cart status").select_option("pending")
            operator.get_by_role("button",name="Filter contact carts").click()
            expect(operator.get_by_text("0 matching carts")).to_be_visible()
            expect(operator.get_by_role("heading",name="Cart #1")).to_have_count(0)
            operator.get_by_role("link",name="Return to inbox").click()
            operator.get_by_label("Contact label for contact 1",exact=True).select_option("follow-up")
            operator.get_by_label("Operator note for contact 1",exact=True).fill("Confirm local pickup")
            operator.get_by_role("button",name="Save contact 1").click()
            expect(operator.get_by_label("Contact label for contact 1",exact=True)).to_have_value("follow-up")
            expect(operator.get_by_label("Operator note for contact 1",exact=True)).to_have_value("Confirm local pickup")
            customer.reload()
            expect(customer.get_by_text("Confirm local pickup",exact=False)).to_have_count(0)
            expect(customer.get_by_role("navigation",name="Cart history pages")).to_contain_text("1 account-owned carts")
            customer.goto(customer_base+"/account?page=2")
            expect(customer.get_by_role("heading",name="Cart #1")).to_have_count(0)
            customer.get_by_role("link",name="Previous cart history").click()
            expect(customer.get_by_role("heading",name="Cart #1")).to_be_visible()
            search=operator.get_by_label("Search contact name or email")
            search.fill("not-a-matching-contact")
            operator.get_by_role("button",name="Search contacts",exact=True).click()
            expect(operator.get_by_role("heading",name="Contact #1")).to_have_count(0)
            assert "not-a-matching-contact" not in operator.url
            expect(search).to_have_value("not-a-matching-contact")
            operator.get_by_role("button",name="Clear contact search").click()
            expect(operator.get_by_role("heading",name="Contact #1")).to_be_visible()
            expect(search).to_have_value("")
            operator.get_by_label("Filter contact label").select_option("new")
            operator.get_by_role("button",name="Apply contact filter").click()
            expect(operator.get_by_role("heading",name="Contact #1")).to_have_count(0)
            operator.get_by_label("Filter contact label").select_option("follow-up")
            operator.get_by_role("button",name="Apply contact filter").click()
            expect(operator.get_by_role("heading",name="Contact #1")).to_be_visible()
            expect(operator.get_by_label("Filter contact label")).to_have_value("follow-up")
            operator.get_by_label("Filter request and cart status").select_option("pending")
            operator.get_by_role("button",name="Apply status filter").click()
            expect(operator.get_by_role("heading",name="Cart #1")).to_have_count(0)
            expect(operator.get_by_role("heading",name="Contact #1")).to_be_visible()
            expect(operator.get_by_label("Filter contact label",exact=True)).to_have_value("follow-up")
            operator.get_by_label("Clear current and historical notes for contact 1 only").check()
            operator.get_by_role("button",name="Clear notes for contact 1").click()
            expect(operator.get_by_label("Operator note for contact 1",exact=True)).to_have_value("")
            expect(operator.get_by_label("Contact label for contact 1",exact=True)).to_have_value("follow-up")
            operator.get_by_role("link",name="Review cart retention").click()
            expect(operator.get_by_role("heading",name="Cart retention review")).to_be_visible()
            expect(operator.get_by_text("No matching closed carts.")).to_be_visible()
            operator.get_by_label("Review age").select_option("30")
            operator.get_by_role("button",name="Review retention").click()
            expect(operator.get_by_label("Review age")).to_have_value("30")
            operator.get_by_role("link",name="Return to inbox").click()
            expect(operator.get_by_role("heading",name="Cart #1")).to_be_visible()
            form=customer.locator('form[action="/account/password"]')
            form.get_by_label("Current password").fill("fixture-password-123")
            form.get_by_label("New password").fill("new-fixture-password-456")
            form.get_by_role("button",name="Change password and sign out everywhere").click()
            expect(customer.get_by_role("button",name="Create local account")).to_be_visible()
            form=customer.locator('form[action="/account/login"]')
            form.get_by_label("Username").fill("local-buyer")
            form.get_by_label("Password").fill("new-fixture-password-456")
            form.get_by_role("button",name="Sign in").click()
            expect(customer.get_by_role("heading",name="Cart #1")).to_be_visible()
            with customer.expect_download() as download:
                customer.get_by_role("link",name="Download my account data").click()
            import json
            data=json.loads(Path(download.value.path()).read_text())
            assert data["username"]=="local-buyer" and len(data["orders"])==1
            assert data["orders"][0]["status"]=="cancelled"
            assert "password_hash" not in data
            form=customer.locator('form[action="/account/close"]')
            form.get_by_label("Password to close account").fill("new-fixture-password-456")
            form.get_by_role("checkbox").check()
            form.get_by_role("button",name="Close local account").click()
            expect(customer.get_by_role("button",name="Create local account")).to_be_visible()
            customer.goto(customer_base+"/cart-status")
            expect(customer.get_by_text("Not found")).to_be_visible()
            browser.close()
        finally:
            for proc in processes:
                proc.terminate()
                proc.wait(timeout=5)
if __name__=="__main__":
    main()
