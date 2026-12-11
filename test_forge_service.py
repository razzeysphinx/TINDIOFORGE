import unittest
from forge_registry import Registry
from forge_service import ForgeService

class ServiceTests(unittest.TestCase):
    def test_authenticated_lifecycle(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        service.auth.create_account("viewer","long-password-2")
        admin=service.auth.login("admin","long-password-1")
        viewer=service.auth.login("viewer","long-password-2")
        with self.assertRaises(PermissionError):
            service.auth.login("admin","wrong")
        with self.assertRaises(PermissionError):
            service.register(viewer,"owner/repo","ui","a"*40,"MIT")
        rid=service.register(admin,"owner/repo","ui","a"*40,"MIT")
        args=(rid,"a"*40,"commercial-reuse","license","security","tests",True)
        with self.assertRaises(PermissionError):
            service.review(viewer,*args)
        service.review(admin,*args)
        self.assertEqual(service.governance.status(rid,"a"*40),"approved")
        self.assertEqual(len(service.search(viewer)),1)
        service.auth.logout(viewer)
        with self.assertRaises(PermissionError):
            service.search(viewer)
        registry.db.execute("UPDATE session SET expires=0")
        with self.assertRaises(PermissionError):
            service.search(admin)
