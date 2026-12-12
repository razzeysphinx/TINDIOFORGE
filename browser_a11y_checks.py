"""Axe WCAG automated checks plus local payload metrics; not a conformance certificate."""
import json,os,subprocess,sys,tempfile,time,socket
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
from forge_generate import generate
from forge_registry import Registry
from forge_service import ForgeService

TAGS=["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]

def audit(page,script,label):
    page.add_script_tag(path=str(script))
    report=page.evaluate("(tags)=>axe.run(document,{runOnly:{type:'tag',values:tags}})",TAGS)
    errors=[dict(id=v["id"],impact=v["impact"],nodes=[n["target"] for n in v["nodes"]]) for v in report["violations"]]
    print(json.dumps({"case":label,"violations":errors,"incomplete":len(report["incomplete"]),"manual_review":[dict(id=v["id"],nodes=[n["target"] for n in v["nodes"]]) for v in report["incomplete"]],"rules_passed":len(report["passes"])}),flush=True)
    return errors

def main():
    script=Path(os.environ["FORGE_AXE_PATH"]).resolve(strict=True)
    errors=[]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        root=Path(tmp)
        browser=p.chromium.launch()
        for industry,item in (("restaurant","Coffee"),("clinic","Consultation"),("retail","Shirt")):
            folder=root/industry
            folder.mkdir()
            files=generate(name="Example "+industry,industry=industry,description="Local business",items=[item],design={"palette":{"restaurant":"warm","clinic":"mist","retail":"cool"}[industry],"heading_font":"editorial","line_height":"relaxed"},pages=[{"slug":"about-team","title":"Team","body":"Meet our local team."}],sections=["catalog","information","request","faq"],content={"faq":[{"question":"How do I request?","answer":"Use the form."}]},component_blocks=[{"component":"feature-grid","title":"Details","rows":[{"label":"Service","value":"By request"}]}])
            for name,value in files.items():
                (folder/name).write_text(value,encoding="utf-8")
            size=sum(len(files[n].encode()) for n in ("index.html","style.css"))
            assert size<65536,"Generated baseline exceeds 64 KiB HTML+CSS budget"
            for width in (390,1280):
                page=browser.new_page(viewport={"width":width,"height":844})
                page.goto((folder/"index.html").as_uri())
                errors.extend(audit(page,script,industry+"-"+str(width)))
                print(json.dumps({"case":industry+"-"+str(width),"html_css_bytes":size,"scroll_width":page.evaluate("document.documentElement.scrollWidth"),"viewport":width}),flush=True)
                page.get_by_role("link",name="Team",exact=True).click()
                expect(page.get_by_role("heading",name="Team",exact=True)).to_be_visible()
                errors.extend(audit(page,script,industry+"-page-"+str(width)))
                page.get_by_role("link",name="Home",exact=True).click()
                expect(page.get_by_role("heading",name="Example "+industry)).to_be_visible()
                page.close()
        folder=root/"component-patterns"
        folder.mkdir()
        blocks=[dict(component=component,title=component,rows=[dict(label="Actual "+str(i),value="Documented information "+str(i)) for i in range(1,4)]) for component in ("editorial-dossier","service-options","implementation-path","service-disclosures")]
        for name,value in generate("Component patterns","retail","",["Example"],component_blocks=blocks).items():
            (folder/name).write_text(value,encoding="utf-8")
        for width in (390,768,1280):
            page=browser.new_page(viewport={"width":width,"height":844})
            page.goto((folder/"index.html").as_uri())
            for block in blocks:
                expect(page.get_by_role("heading",name=block["title"],exact=True)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            errors.extend(audit(page,script,"component-patterns-"+str(width)))
            page.close()
        db=root/"forge.db"
        registry=Registry(db)
        ForgeService(registry).auth.create_account("admin","long-password-1","admin")
        registry.close()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        server=subprocess.Popen([sys.executable,"forge_web.py","--db",str(db),"--port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            base="http://127.0.0.1:"+str(port)
            for _ in range(50):
                try:
                    with urlopen(base+"/health",timeout=1):
                        break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError("Dashboard did not start")
            for width in (390,1280):
                # CSP bypass is isolated to test-script injection, never application behavior.
                page=browser.new_page(viewport={"width":width,"height":844},bypass_csp=True)
                page.goto(base)
                errors.extend(audit(page,script,"sign-in-"+str(width)))
                page.locator('#login [name=username]').fill("admin")
                page.locator('#login [name=password]').fill("long-password-1")
                page.get_by_role("button",name="Sign in").click()
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#motion-effect option")).to_have_count(10)
                expect(page.locator("#catalog-empty")).to_be_visible()
                expect(page.locator("#catalog-table")).to_be_hidden()
                expect(page.get_by_role("group",name="Preview viewport")).to_be_visible()
                errors.extend(audit(page,script,"workspace-"+str(width)))
                page.close()
        finally:
            server.terminate()
            server.wait(timeout=5)
        browser.close()
    if errors:
        raise AssertionError("Automated WCAG rule violations: "+json.dumps(errors))
    print("Automated WCAG checks passed; manual review remains required")

if __name__=="__main__":
    main()
