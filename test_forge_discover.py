import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_discover import discover

class DiscoveryTests(unittest.TestCase):
    def test_update_preserves_approval(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        sha=["a"*40]
        def reader(path):
            if "/commits/" in path:
                return {"sha":sha[0]}
            return {"full_name":"owner/repo","default_branch":"main","license":{"spdx_id":"MIT"}}
        first=discover(service,token,"owner/repo","ui",reader)
        self.assertTrue(first["new_version"])
        self.assertEqual(first["metadata"]["default_branch"],"main")
        self.assertEqual(registry.db.execute("SELECT count(*) FROM discovery_manifest").fetchone()[0],1)
        self.assertFalse(discover(service,token,"owner/repo","ui",reader)["new_version"])
        service.review(token,first["id"],sha[0],"commercial-reuse","license","security","tests",True)
        sha[0]="b"*40
        second=discover(service,token,"owner/repo","ui",reader)
        self.assertEqual(second["status"],"quarantined")
        self.assertEqual(service.governance.status(first["id"],"a"*40),"approved")
        with self.assertRaises(ValueError):
            discover(service,token,"../repo","ui",reader)
