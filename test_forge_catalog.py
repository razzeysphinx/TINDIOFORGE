import unittest
from forge_registry import Registry
from forge_service import ForgeService

class CatalogTests(unittest.TestCase):
    def test_version_status(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        rid=service.register(token,"owner/repo","ui","a"*40,"MIT")
        self.assertEqual(service.catalog(token)[0]["status"],"quarantined")
        service.review(token,rid,"a"*40,"commercial-reuse","license","security","tests",True)
        self.assertEqual(service.catalog(token)[0]["status"],"approved")
        service.register(token,"owner/repo","ui","b"*40,"MIT")
        self.assertEqual([r["status"] for r in service.catalog(token)],["approved","quarantined"])
        with self.assertRaises(PermissionError):
            service.catalog("invalid")
