import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_jobs import DiscoveryJobs
from forge_inventory import Inventory
from test_forge_upstream import blob
from urllib.error import HTTPError
from forge_discover import RateLimited
import time

class DiscoveryJobTests(unittest.TestCase):
    def setUp(self):
        self.registry=Registry(":memory:")
        self.addCleanup(self.registry.close)
        self.service=ForgeService(self.registry)
        self.service.auth.create_account("admin","long-password-1","admin")
        self.token=self.service.auth.login("admin","long-password-1")
        self.rid=self.service.register(self.token,"owner/repo","ui","a"*40,"MIT")
    def test_job_and_update(self):
        jobs=DiscoveryJobs(self.service)
        job=jobs.create(self.token,[self.rid])["id"]
        self.service.review(self.token,self.rid,"a"*40,"commercial-reuse","MIT","checked","tested",True)
        def reader(path):
            if "/commits/" in path:
                return {"sha":"b"*40}
            return {"full_name":"owner/repo","default_branch":"main","license":{"spdx_id":"MIT"}}
        self.assertEqual(jobs.step(self.token,job,reader)["status"],"completed")
        self.assertEqual(jobs.list(self.token)[0]["tasks"][0]["result"]["status"],"quarantined")
        self.assertEqual(self.service.governance.status(self.rid,"a"*40),"approved")
        job=jobs.create(self.token,[self.rid])["id"]
        self.assertEqual(jobs.cancel(self.token,job)["status"],"cancelled")
        self.assertEqual(jobs.step(self.token,job,reader)["status"],"cancelled")
    def test_rate_limit_keeps_task_queued(self):
        jobs=DiscoveryJobs(self.service)
        job=jobs.create(self.token,[self.rid])["id"]
        retry=int(time.time())+600
        def reader(path):
            raise RateLimited(retry)
        self.assertEqual(jobs.step(self.token,job,reader)["retry_at"],retry)
        self.assertEqual(jobs.list(self.token)[0]["tasks"][0]["status"],"queued")
        def forbidden(path):
            self.fail("Must not retry before rate limit reset")
        self.assertEqual(jobs.step(self.token,job,forbidden)["retry_at"],retry)
    def test_inventory(self):
        scan=Inventory(self.service)
        self.assertEqual(scan.get(self.token,self.rid,"a"*40)["status"],"not-scanned")
        def reader(path):
            if "package.json" in path:
                return blob('{"dependencies":{"react":"^19.0.0"}}',"package.json")
            raise HTTPError(path,404,"Not found",{},None)
        result=scan.scan(self.token,self.rid,"a"*40,reader)
        self.assertEqual(result["manifests"]["package.json"]["declared"]["dependencies"],{"react":"^19.0.0"})
        self.assertEqual(result["manifests"]["requirements.txt"]["status"],"not-found")
        self.assertEqual(scan.get(self.token,self.rid,"a"*40)["status"],"scanned")

    def test_lease_prevents_duplicate_and_expiry_recovers(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"shared.db"
            a=Registry(path)
            b=None
            try:
                sa=ForgeService(a)
                sa.auth.create_account("admin","long-password-1","admin")
                token=sa.auth.login("admin","long-password-1")
                rid=sa.register(token,"owner/repo","ui","a"*40,"MIT")
                first=DiscoveryJobs(sa)
                job=first.create(token,[rid])["id"]
                b=Registry(path)
                second=DiscoveryJobs(ForgeService(b))
                def reader(p):
                    if "/commits/" in p:
                        return {"sha":"b"*40}
                    self.assertIsNone(second.ready_job())
                    self.assertEqual(second.step(token,job,lambda _:self.fail("duplicate network work"))["status"],"queued")
                    return {"full_name":"owner/repo","default_branch":"main","license":{"spdx_id":"MIT"}}
                self.assertEqual(first.step(token,job,reader)["status"],"completed")
                job=first.create(token,[rid])["id"]
                with a.db:
                    a.db.execute("UPDATE discovery_task SET status='running',lease_token='expired',lease_until=0 WHERE job_id=?",(job,))
                self.assertEqual(second.ready_job(),job)
                def retry_reader(p):
                    return {"sha":"c"*40} if "/commits/" in p else {"full_name":"owner/repo","default_branch":"main","license":{"spdx_id":"MIT"}}
                self.assertEqual(second.step(token,job,retry_reader)["status"],"completed")
                job=first.create(token,[rid])["id"]
                def cancelled_reader(p):
                    if "/commits/" in p:
                        return {"sha":"d"*40}
                    second.cancel(token,job)
                    return {"full_name":"owner/repo","default_branch":"main","license":{"spdx_id":"MIT"}}
                result=first.step(token,job,cancelled_reader)
                self.assertEqual(result["status"],"cancelled")
                self.assertTrue(result["discarded_stale_result"])
                self.assertEqual(sa.governance.status(rid,"d"*40),"quarantined")
            finally:
                if b:
                    b.close()
                a.close()
    def test_rate_wait_does_not_block_unrelated_job(self):
        jobs=DiscoveryJobs(self.service)
        waiting=jobs.create(self.token,[self.rid])["id"]
        def limited(path):
            raise RateLimited(int(time.time())+600)
        jobs.step(self.token,waiting,limited)
        other=jobs.create(self.token,[self.rid])["id"]
        self.assertEqual(jobs.ready_job(),other)
