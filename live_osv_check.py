"""Explicit live advisory API smoke check; no package install."""
from forge_vulnerabilities import query_osv
def main():
    data=query_osv([{"package":{"ecosystem":"npm","name":"lodash"},"version":"4.17.20"}])
    assert len(data["results"])==1
    assert data["results"][0].get("vulns"),"Expected known advisories for deliberately old test fixture"
    print("OSV advisory lookup returned known IDs for the exact public test package")
if __name__=="__main__":
    main()
