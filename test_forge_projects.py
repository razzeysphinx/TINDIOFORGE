import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_projects import Projects

class ProjectTests(unittest.TestCase):
    def test_save_revision_and_isolation(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("a","long-password-1")
        service.auth.create_account("b","long-password-2")
        a=service.auth.login("a","long-password-1")
        b=service.auth.login("b","long-password-2")
        p=Projects(service)
        brief=dict(name="Shop",industry="retail",description="",items=["Item"])
        saved=p.save(a,brief)
        self.assertEqual(p.list(b),[])
        with self.assertRaises(ValueError):
            p.save(b,brief,saved["id"],1)
        brief["name"]="Updated"
        self.assertEqual(p.save(a,brief,saved["id"],1)["revision"],2)
        with self.assertRaises(ValueError):
            p.save(a,brief,saved["id"],1)
        self.assertEqual(p.list(a)[0]["brief"]["name"],"Updated")

        self.assertEqual(p.history(b,saved["id"]),[])
        self.assertEqual(len(p.history(a,saved["id"])),2)
        with self.assertRaises(ValueError):
            p.restore(b,saved["id"],2,1)
        self.assertEqual(p.restore(a,saved["id"],2,1)["revision"],3)
        self.assertEqual(p.list(a)[0]["brief"]["name"],"Shop")
        self.assertEqual(len(p.history(a,saved["id"])),3)
