"""Opt-in local scheduler. Run within the existing single-process server, never in cloud."""
import time
from forge_jobs import DiscoveryJobs

class Scheduler:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.jobs=DiscoveryJobs(service)
        self.db.execute("""CREATE TABLE IF NOT EXISTS discovery_schedule(
          resource_id INTEGER PRIMARY KEY REFERENCES resource(id),
          owner TEXT NOT NULL REFERENCES account(username), interval_hours INTEGER NOT NULL,
          next_at INTEGER NOT NULL, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)))""")
    def set(self,token,resource_id,interval_hours,enabled):
        owner=self.jobs.admin(token)
        if type(resource_id) is not int or type(interval_hours) is not int or not 6<=interval_hours<=720 or type(enabled) is not bool:
            raise ValueError("Invalid schedule")
        with self.db:
            self.db.execute("INSERT INTO discovery_schedule VALUES (?,?,?,?,?) ON CONFLICT(resource_id) DO UPDATE SET owner=excluded.owner,interval_hours=excluded.interval_hours,next_at=excluded.next_at,enabled=excluded.enabled",(resource_id,owner,interval_hours,int(time.time())+interval_hours*3600,int(enabled)))
        return {"ok":True}
    def list(self,token):
        self.jobs.admin(token)
        return [dict(resource_id=r,owner=o,interval_hours=h,next_at=n,enabled=bool(e)) for r,o,h,n,e in self.db.execute("SELECT resource_id,owner,interval_hours,next_at,enabled FROM discovery_schedule ORDER BY resource_id")]
    def tick(self,token,now=None,reader=None):
        self.jobs.admin(token)
        now=int(time.time()) if now is None else now
        # At most one newly scheduled job and one network task per tick.
        with self.db:
            row=self.db.execute("""SELECT s.resource_id,s.interval_hours FROM discovery_schedule s JOIN account a ON a.username=s.owner
              WHERE enabled=1 AND next_at<=? AND a.role='admin'
              AND NOT EXISTS(SELECT 1 FROM discovery_task t JOIN discovery_job j ON j.id=t.job_id WHERE t.resource_id=s.resource_id AND t.status='queued' AND j.status='queued')
              ORDER BY next_at,resource_id LIMIT 1""",(now,)).fetchone()
            if row:
                rid,hours=row
                # Inline creation keeps schedule advancement and queue insertion atomic.
                owner=self.db.execute("SELECT owner FROM discovery_schedule WHERE resource_id=?",(rid,)).fetchone()[0]
                jid=self.db.execute("INSERT INTO discovery_job(owner,status) VALUES (?,'queued')",(owner,)).lastrowid
                self.db.execute("INSERT INTO discovery_task(job_id,resource_id,status) VALUES (?,?,'queued')",(jid,rid))
                self.db.execute("UPDATE discovery_schedule SET next_at=? WHERE resource_id=?",(now+hours*3600,rid))
        pending=self.db.execute("SELECT id FROM discovery_job WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
        if pending:
            return self.jobs.step(token,pending[0],reader) if reader else self.jobs.step(token,pending[0])
        return {"status":"idle"}
