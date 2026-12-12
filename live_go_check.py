"""Read pinned public Go declarations; no module downloads or code execution."""
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
REPO="spf13/cobra"
PIN="adbc8813901bba65827259daa8e22ff94ec1f30e"
def main():
    registry=Registry(":memory:")
    try:
        service=ForgeService(registry)
        service.auth.create_account("fixture","long-password-1","admin")
        token=service.auth.login("fixture","long-password-1")
        rid=service.register(token,REPO,"research",PIN,"UNKNOWN")
        inventory=Inventory(service)
        inventory.scan(token,rid,PIN)
        manifest=inventory.go_manifest(token,rid,PIN)
        assert manifest["module"]=="github.com/spf13/cobra" and len(manifest["packages"])==4
        report=Vulnerabilities(service).scan(token,rid,PIN)
        assert report["queried"]==4 and report["coverage"]=="partial"
        assert report["go_manifest_sha256"]==manifest["sha256"]
        print("Live pinned Go declaration and OSV check:",report["queried"],"declared versions; partial scope")
    finally:
        registry.close()
if __name__=="__main__":
    main()
