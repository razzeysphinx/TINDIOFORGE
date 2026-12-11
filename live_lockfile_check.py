"""Live public pinned npm lockfile and SBOM verification; no installation."""
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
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
        scanner=Vulnerabilities(s)
        job=scanner.start(t,rid,PIN)
        assert job["total"]>100
        for _ in range(20):
            job=scanner.step(t,job["id"])
            if job["status"]=="completed":
                break
        assert job["status"]=="completed",job
        result=scanner.get(t,rid,PIN)["result"]
        assert result["queried"]==job["total"] and result["lockfile_sha256"]==lock["sha256"]
        print("Live multi-batch OSV scan:",result["queried"],"exact versions,",result["matches"],"packages with advisory matches")
    finally:
        r.close()
if __name__=="__main__":
    main()
