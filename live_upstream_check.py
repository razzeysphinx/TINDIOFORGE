"""Live pinned CC0 source fixture, reviewed for this ephemeral acceptance test."""
import io
import zipfile
from forge_registry import Registry
from forge_service import ForgeService
from forge_upstream import Upstream
from forge_assembly import export_assembled

REPO="mdn/learning-area"
PIN="21973263ba859ff3477919087b488157f9d618a6"
PATH="accessibility/html/dino-info.html"

def main():
    registry=Registry(":memory:")
    try:
        service=ForgeService(registry)
        service.auth.create_account("fixture","long-password-1","admin")
        token=service.auth.login("fixture","long-password-1")
        rid=service.register(token,REPO,"accessibility example",PIN,"CC0-1.0")
        # License and file inspected at the pinned commit; approval is for this
        # isolated test fixture only, never persisted to a user's registry.
        service.review(token,rid,PIN,"commercial-reuse","Root LICENSE blob 670154e3538863b2d9891fd5483160fbdfc89164: CC0 1.0 Universal","Body contains only a descriptive paragraph; no active content or external references","Fail-closed parser and upstream tests",True)
        upstream=Upstream(service)
        item=upstream.import_fragment(token,rid,PIN,PATH,"Pinned file blob 64ba63e8373904a4e1b85bad585432a70745c9aa; root CC0; descriptive paragraph only")
        assert "Tyrannosaurus Rex" in upstream.preview(token,item["id"])["html"]
        for industry in ("restaurant","clinic","retail"):
            brief=dict(name="Fixture",industry=industry,description="",items=["Item"],fragment_ids=[item["id"]])
            with zipfile.ZipFile(io.BytesIO(export_assembled(service,token,brief))) as archive:
                assert "Tyrannosaurus Rex" in archive.read("index.html").decode()
                assert "CC0 1.0 Universal" in archive.read("licenses/"+str(item["id"])+".txt").decode()
                assert PIN in archive.read("THIRD_PARTY.json").decode()
        print("Pinned public source, license, preview and three assembled exports verified")
    finally:
        registry.close()

if __name__=="__main__":
    main()
