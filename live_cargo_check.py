
"""Read a real pinned public Cargo.lock and query exact public versions; never install crates."""
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
REPO="sharkdp/hexyl"
PIN="6ecc29b9c8c84d08a7e860f7f69c22b113b480ea"
def main():
    r=Registry(":memory:")
    try:
        s=ForgeService(r)
        s.auth.create_account("fixture","long-password-1","admin")
        t=s.auth.login("fixture","long-password-1")
        rid=s.register(t,REPO,"research",PIN,"UNKNOWN")
        inv=Inventory(s)
        inv.scan(t,rid,PIN)
        lock=inv.lockfile(t,rid,PIN,kind="cargo")
        assert lock["lockfile_version"]==4 and len(lock["packages"])>20
        bom=inv.sbom(t,rid,PIN)
        assert all(p["purl"].startswith("pkg:cargo/") for p in bom["components"])
        assert lock["edges"] and bom["dependencies"]
        print("Live Cargo graph:",len(lock["edges"]),"resolved public edges;",len(lock["unresolved_edges"]),"unresolved public-source edges")
        scanner=Vulnerabilities(s)
        job=scanner.start(t,rid,PIN)
        for _ in range(20):
            job=scanner.step(t,job["id"])
            if job["status"]=="completed":
                break
        assert job["status"]=="completed",job
        result=scanner.get(t,rid,PIN)["result"]
        assert result["cargo_lockfile_sha256"]==lock["sha256"] and result["queried"]==job["total"]
        print("Live pinned Cargo inventory and OSV:",result["queried"],"exact public crate versions; advisory matches:",result["matches"])
    finally:
        r.close()
if __name__=="__main__":
    main()
