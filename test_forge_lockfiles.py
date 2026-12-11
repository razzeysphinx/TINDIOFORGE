import json,unittest
from urllib.error import HTTPError
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
from forge_versions import Versions
from forge_lockfiles import parse_npm
from test_forge_upstream import blob

class LockfileTests(unittest.TestCase):
    def test_pinned_lockfile_sbom_advisory_gate(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        rid=s.register(t,"owner/repo","ui","a"*40,"MIT")
        inv=Inventory(s)
        def reader(path):
            if "package-lock.json" in path:
                return blob(json.dumps({"lockfileVersion":3,"packages":{"":{},"node_modules/example":{"version":"1.0.0"},"node_modules/example/node_modules/lodash":{"version":"4.17.20"},"node_modules/local":{"link":True}}}),"package-lock.json")
            if "package.json" in path:
                return blob('{"dependencies":{"example":"^1"}}',"package.json")
            raise HTTPError(path,404,"missing",{},None)
        inv.scan(t,rid,"a"*40,reader)
        lock=inv.lockfile(t,rid,"a"*40,reader)
        self.assertEqual(len(lock["packages"]),2)
        self.assertEqual(len(lock["unresolved"]),1)
        self.assertEqual(len(inv.sbom(t,rid,"a"*40)["components"]),2)
        inv.scan(t,rid,"a"*40,reader)
        self.assertEqual(inv.sbom(t,rid,"a"*40)["bomFormat"],"CycloneDX")
        s.review(t,rid,"a"*40,"commercial-reuse","license","review","test",True)
        def osv(queries):
            self.assertEqual([q["package"]["name"] for q in queries],["example","lodash"])
            return {"results":[{},{"vulns":[{"id":"TEST-ADVISORY"}]}]}
        report=Vulnerabilities(s).scan(t,rid,"a"*40,osv)
        self.assertEqual(report["matches"],1)
        self.assertEqual(report["lockfile_sha256"],lock["sha256"])
        self.assertEqual(Versions(s).manifest(t,rid,"a"*40)["security"]["status"],"advisories-found")
        self.assertEqual(s.governance.status(rid,"a"*40),"approved")
        with self.assertRaises(ValueError):
            s.review(t,rid,"a"*40,"commercial-reuse","license","review","test",True)
        s.review(t,rid,"a"*40,"unknown","license","review","test",False)
        self.assertEqual(s.governance.status(rid,"a"*40),"rejected")
    def test_unsupported_and_invalid(self):
        with self.assertRaises(ValueError):
            parse_npm('{"lockfileVersion":1}')
        result=parse_npm('{"lockfileVersion":2,"packages":{"node_modules/alias":{"name":"different","version":"1.0.0"},"node_modules/remote":{"version":"1.0.0","resolved":"https://example.org/x"}}}')
        self.assertFalse(result["packages"])
        self.assertEqual(len(result["unresolved"]),2)
