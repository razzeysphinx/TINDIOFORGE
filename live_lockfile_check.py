"""Live public pinned npm lockfile and SBOM verification; no installation."""
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
REPO="mdn/express-locallibrary-tutorial"
PIN="52c8a3dd5013bd59c08ff3940adac94a3116bc0f"
def main():
    r=Registry(":memory:")
    try:
        s=ForgeService(r)
        s.auth.create_account("fixture","long-password-1","admin")
        t=s.auth.login("fixture","long-password-1")
        rid=s.register(t,REPO,"research",PIN,"UNKNOWN")
        inventory=Inventory(s)
        inventory.scan(t,rid,PIN)
        lock=inventory.lockfile(t,rid,PIN)
        assert lock["lockfile_version"]==3 and len(lock["packages"])>100
        report=inventory.sbom(t,rid,PIN)
        assert report["bomFormat"]=="CycloneDX" and len(report["components"])>100
        assert all(p["purl"].startswith("pkg:npm/") for p in report["components"])
        print("Live pinned npm lockfile and component SBOM:",len(report["components"]),"unique registry package versions")
    finally:
        r.close()
if __name__=="__main__":
    main()
