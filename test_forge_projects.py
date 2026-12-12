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

    def test_saved_application_revision_tests_are_read_only_and_owner_scoped(self):
        from forge_application import ScenarioSuites
        from test_forge_application import CONFIG
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-1")
        a=s.auth.login("a","long-password-1")
        b=s.auth.login("b","long-password-1")
        p=Projects(s)
        suites=ScenarioSuites(s)
        brief=dict(name="Shop",industry="retail",description="",items=["Coffee"],application=CONFIG)
        pid=p.save(a,brief)["id"]
        p.save(a,dict(brief,application=dict(CONFIG,rates=[{"item":"Coffee","price_minor":10000}])),pid,1)
        cases=[dict(name="Original price",values={"item":"Coffee","quantity":"1"},expected_total_minor=12500)]
        suite=suites.save(a,"Price checks","PHP",cases)
        sid=suite["id"]
        self.assertEqual(p.test_saved_application(a,pid,1,sid,1)["passed"],1)
        self.assertEqual(p.test_saved_application(a,pid,2,sid,1)["passed"],0)
        self.assertEqual(p.list(a)[0]["revision"],2)
        self.assertEqual(len(p.history(a,pid)),2)
        with self.assertRaises(ValueError):
            p.test_saved_application(b,pid,1,sid,1)
        other=p.save(b,brief)["id"]
        with self.assertRaises(LookupError):
            p.test_saved_application(b,other,1,sid,1)
        suites.save(a,"Price checks","USD",cases,sid,1)
        for version in (1,2):
            with self.assertRaises(ValueError):
                p.test_saved_application(a,pid,1,sid,version)

    def test_bounded_revision_summary_and_comparison(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-1")
        a=s.auth.login("a","long-password-1")
        b=s.auth.login("b","long-password-1")
        p=Projects(s)
        brief=dict(name="Shop",industry="retail",description="Original",items=["Item"])
        pid=p.save(a,brief)["id"]
        p.save(a,dict(brief,name="Changed",sections=["catalog"]),pid,1)
        p.save(a,brief,pid,2)
        self.assertEqual(p.history_page(a,pid,2),{"total":3,"rows":[{"revision":3,"name":"Shop"},{"revision":2,"name":"Changed"}]})
        self.assertEqual(p.history_page(a,pid,2,2)["rows"],[{"revision":1,"name":"Shop"}])
        self.assertEqual(p.compare(a,pid,1,2)["changes"],[{"field":"name","change":"changed"},{"field":"sections","change":"added"}])
        self.assertEqual(p.compare(a,pid,2,3)["changes"],[{"field":"name","change":"changed"},{"field":"sections","change":"removed"}])
        self.assertEqual(p.compare(a,pid,1,3)["changes"],[])
        for action in (lambda:p.history_page(b,pid),lambda:p.compare(b,pid,1,2),lambda:p.compare(a,pid,1,999),lambda:p.history_page(a,pid,101),lambda:p.history_page(a,pid,1,-1),lambda:p.compare(a,pid,True,1)):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(p.restore(a,pid,3,2)["revision"],4)
        self.assertEqual(p.list(a)[0]["brief"]["name"],"Changed")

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
