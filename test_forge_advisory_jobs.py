import json,unittest
from urllib.error import HTTPError,URLError
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
from forge_discover import require_public
from test_forge_upstream import blob

class AdvisoryJobTests(unittest.TestCase):
    def test_batches_resume_and_atomic_publication(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        rid=s.register(t,"owner/repo","ui","a"*40,"MIT")
        inv=Inventory(s)
        def reader(path):
            if "package-lock.json" in path:
                return blob(json.dumps({"lockfileVersion":3,"packages":{"node_modules/pkg"+str(i):{"version":"1.0.0"} for i in range(205)}}),"package-lock.json")
            if "package.json" in path:
                return blob("{}","package.json")
            raise HTTPError(path,404,"missing",{},None)
        inv.scan(t,rid,"a"*40,reader)
        inv.lockfile(t,rid,"a"*40,reader)
        scanner=Vulnerabilities(s)
        job=scanner.start(t,rid,"a"*40)["id"]
        self.assertEqual(scanner.start(t,rid,"a"*40)["id"],job)
        with self.assertRaises(ValueError):
            s.review(t,rid,"a"*40,"commercial-reuse","license","review","test",True)
        calls=[]
        def osv(queries):
            calls.append(len(queries))
            return {"results":[{"vulns":[{"id":"TEST"}]} if q["package"]["name"]=="pkg204" else {} for q in queries]}
        self.assertEqual(scanner.step(t,job,osv)["processed"],100)
        self.assertEqual(scanner.get(t,rid,"a"*40)["status"],"not-scanned")
        scanner=Vulnerabilities(s)
        with self.assertRaises(URLError):
            scanner.step(t,job,lambda q:(_ for _ in ()).throw(URLError("fixture")))
        self.assertEqual(scanner.status(t,job)["processed"],100)
        self.assertEqual(scanner.step(t,job,osv)["processed"],200)
        self.assertEqual(scanner.step(t,job,osv)["status"],"completed")
        self.assertEqual(calls,[100,100,5])
        report=scanner.get(t,rid,"a"*40)["result"]
        self.assertEqual(report["queried"],205)
        self.assertEqual(report["matches"],1)
        second=scanner.start(t,rid,"a"*40)["id"]
        scanner.step(t,second,osv)
        scanner.cancel(t,second)
        self.assertEqual(scanner.get(t,rid,"a"*40)["result"],report)
        third=scanner.start(t,rid,"a"*40)["id"]
        # New inventory data invalidates the snapshot before a subsequent step.
        with r.db:
            current=inv.get(t,rid,"a"*40)["result"]
            current["note"]="changed fixture"
            r.db.execute("UPDATE dependency_inventory SET result=? WHERE resource_id=? AND sha=?",(json.dumps(current),rid,"a"*40))
        self.assertEqual(scanner.step(t,third,lambda _:self.fail("stale scan must not call OSV"))["status"],"stale")
        self.assertEqual(scanner.get(t,rid,"a"*40)["result"],report)
    def test_public_verification(self):
        self.assertFalse(require_public("owner/repo",lambda path:{"full_name":"owner/repo","private":False})["private"])
        with self.assertRaises(PermissionError):
            require_public("owner/repo",lambda path:{"full_name":"owner/repo","private":True})
