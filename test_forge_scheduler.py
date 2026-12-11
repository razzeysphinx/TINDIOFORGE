import time,unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_scheduler import Scheduler

class SchedulerTests(unittest.TestCase):
    def test_due_schedule_runs_once_preserves_approval(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        s.auth.create_account("viewer","long-password-2","viewer")
        token=s.auth.login("admin","long-password-1")
        viewer=s.auth.login("viewer","long-password-2")
        rid=s.register(token,"owner/repo","ui","a"*40,"MIT")
        s.review(token,rid,"a"*40,"commercial-reuse","MIT","reviewed","tested",True)
        q=Scheduler(s)
        with self.assertRaises(PermissionError):
            q.set(viewer,rid,24,True)
        q.set(token,rid,24,True)
        now=int(time.time())+86401
        def reader(path):
            return {"sha":"b"*40} if "/commits/" in path else {"full_name":"owner/repo","default_branch":"main","license":{"spdx_id":"MIT"}}
        self.assertEqual(q.tick(token,now=now,reader=reader)["status"],"completed")
        self.assertEqual(q.tick(token,now=now,reader=reader)["status"],"idle")
        self.assertEqual(s.governance.status(rid,"a"*40),"approved")
        self.assertEqual(s.governance.status(rid,"b"*40),"quarantined")
        q.set(token,rid,24,False)
        self.assertEqual(q.tick(token,now=now+86401,reader=reader)["status"],"idle")

    def test_private_session_renewal_requires_current_admin(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        token=s.auth.login("admin","long-password-1")
        with r.db:
            r.db.execute("UPDATE session SET expires=?",(int(time.time())+10,))
        s.auth.renew_scheduler_session(token)
        self.assertGreater(r.db.execute("SELECT expires FROM session").fetchone()[0],int(time.time())+3500)
        with r.db:
            r.db.execute("UPDATE account SET role='viewer'")
        with self.assertRaises(PermissionError):
            s.auth.renew_scheduler_session(token)
