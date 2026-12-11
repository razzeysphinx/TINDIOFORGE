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
