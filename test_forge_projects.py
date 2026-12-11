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

    def test_duplicate_saved_revision_and_owner(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-1")
        a=s.auth.login("a","long-password-1")
        b=s.auth.login("b","long-password-1")
        p=Projects(s)
        original=p.save(a,dict(name="Shop",industry="retail",description="Original",items=["Item"]))
        with self.assertRaises(ValueError):
            p.duplicate(b,original["id"],1,"Copy")
        with self.assertRaises(ValueError):
            p.duplicate(a,original["id"],2,"Copy")
        copy=p.duplicate(a,original["id"],1,"Copy")
        self.assertNotEqual(copy["id"],original["id"])
        self.assertEqual(copy["revision"],1)
        self.assertEqual(p.list(a)[1]["brief"]["description"],"Original")
        self.assertEqual(len(p.history(a,original["id"])),1)

    def test_archive_is_reversible_and_invalidates_stale_writers(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-1")
        a=s.auth.login("a","long-password-1")
        b=s.auth.login("b","long-password-1")
        p=Projects(s)
        brief=dict(name="Shop",industry="retail",description="",items=["Item"])
        original=p.save(a,brief)
        pid=original["id"]
        with self.assertRaises(ValueError):
            p.set_archived(b,pid,1,True)
        self.assertEqual(p.set_archived(a,pid,1,True)["revision"],2)
        self.assertEqual(p.list(a),[])
        self.assertEqual(p.list(b,archived=True),[])
        self.assertEqual(p.list(a,archived=True)[0]["id"],pid)
        for revision in (1,2):
            with self.assertRaises(ValueError):
                p.save(a,brief,pid,revision)
            with self.assertRaises(ValueError):
                p.duplicate(a,pid,revision,"Copy")
        with self.assertRaises(ValueError):
            p.set_archived(a,pid,1,False)
        self.assertEqual(p.set_archived(a,pid,2,False)["revision"],3)
        self.assertEqual(p.list(a)[0]["brief"],brief)
        self.assertEqual(len(p.history(a,pid)),3)
        self.assertEqual(p.save(a,brief,pid,3)["revision"],4)
