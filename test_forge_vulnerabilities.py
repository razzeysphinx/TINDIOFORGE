import unittest
from urllib.error import HTTPError
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities,extract
from test_forge_upstream import blob

class VulnerabilityTests(unittest.TestCase):
    def test_exact_scope_and_persisted_report(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        rid=service.register(token,"owner/repo","ui","a"*40,"MIT")
        scanner=Vulnerabilities(service)
        with self.assertRaises(ValueError):
            scanner.scan(token,rid,"a"*40)
        def reader(path):
            if "package.json" in path:
                return blob('{"dependencies":{"lodash":"4.17.20","react":"^19.0.0"}}',"package.json")
            return blob("Django==3.2.0\nrequests>=2\n","requirements.txt")
        Inventory(service).scan(token,rid,"a"*40,reader)
        def osv(queries):
            self.assertEqual(len(queries),2)
            self.assertEqual(queries[0]["package"]["name"],"django")
            self.assertEqual(queries[1]["version"],"4.17.20")
            return {"results":[{},{"vulns":[{"id":"TEST-ADVISORY"}]}]}
        report=scanner.scan(token,rid,"a"*40,osv)
        self.assertEqual(report["coverage"],"partial")
        self.assertEqual(report["matches"],1)
        self.assertEqual(len(report["unresolved"]),2)
        self.assertEqual(scanner.get(token,rid,"a"*40)["result"],report)
        with self.assertRaises(ValueError):
            scanner.scan(token,rid,"a"*40,lambda q:{"results":[{},{"next_page_token":"next"}]})
        self.assertEqual(scanner.get(token,rid,"a"*40)["result"],report)
