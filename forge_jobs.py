"""Persistent bounded local discovery jobs. No daemon or external scheduling."""
import json
import time
import secrets
from urllib.error import URLError
from forge_discover import discover,fetch,RateLimited

class DiscoveryJobs:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS discovery_job(
          id INTEGER PRIMARY KEY,owner TEXT NOT NULL REFERENCES account(username),
          status TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS discovery_task(
          job_id INTEGER NOT NULL REFERENCES discovery_job(id),
          resource_id INTEGER NOT NULL REFERENCES resource(id),
          status TEXT NOT NULL,result TEXT,PRIMARY KEY(job_id,resource_id));
        """)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            columns={r[1] for r in self.db.execute("PRAGMA table_info(discovery_task)")}
            for name,definition in (("lease_token","TEXT"),("lease_until","REAL NOT NULL DEFAULT 0"),("retry_at","REAL NOT NULL DEFAULT 0")):
                if name not in columns:
                    self.db.execute("ALTER TABLE discovery_task ADD COLUMN "+name+" "+definition)
            if "retry_at" not in columns:
                for job,rid,payload in self.db.execute("SELECT job_id,resource_id,result FROM discovery_task WHERE status='queued' AND result IS NOT NULL"):
                    retry=json.loads(payload).get("retry_at",0)
                    self.db.execute("UPDATE discovery_task SET retry_at=? WHERE job_id=? AND resource_id=?",(retry,job,rid))
    def admin(self,token):
        name,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        return name
    def create(self,token,resource_ids):
        owner=self.admin(token)
        if not isinstance(resource_ids,list) or not 1<=len(resource_ids)<=20 or any(type(i) is not int or i<=0 for i in resource_ids) or len(set(resource_ids))!=len(resource_ids):
            raise ValueError("Select 1–20 unique resources")
        with self.db:
            job=self.db.execute("INSERT INTO discovery_job(owner,status) VALUES (?,'queued')",(owner,)).lastrowid
            self.db.executemany("INSERT INTO discovery_task(job_id,resource_id,status) VALUES (?,?,'queued')",[(job,i) for i in resource_ids])
        return {"id":job}
    def list(self,token):
        self.admin(token)
        result=[]
        for id_,owner,status,created in self.db.execute("SELECT id,owner,status,created_at FROM discovery_job ORDER BY id DESC LIMIT 50"):
            tasks=[dict(resource_id=rid,status=state,result=json.loads(payload) if payload else None) for rid,state,payload in self.db.execute("SELECT resource_id,status,result FROM discovery_task WHERE job_id=? ORDER BY resource_id",(id_,))]
            result.append(dict(id=id_,owner=owner,status=status,created_at=created,tasks=tasks))
        return result
    def ready_job(self,now=None):
        now=time.time() if now is None else now
        row=self.db.execute("""SELECT j.id FROM discovery_job j JOIN discovery_task t ON j.id=t.job_id
            WHERE j.status='queued' AND ((t.status='queued' AND t.retry_at<=?) OR (t.status='running' AND t.lease_until<=?))
            ORDER BY j.id LIMIT 1""",(now,now)).fetchone()
        return row[0] if row else None
    def step(self,token,job_id,reader=fetch):
        self.admin(token)
        now=time.time()
        lease=secrets.token_hex(16)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT status FROM discovery_job WHERE id=?",(job_id,)).fetchone()
            if not row:
                raise LookupError("Job unavailable")
            if row[0]!="queued":
                return {"id":job_id,"status":row[0]}
            # Recover expired work; an old worker cannot publish its stale task result.
            self.db.execute("UPDATE discovery_task SET status='queued',lease_token=NULL,lease_until=0 WHERE job_id=? AND status='running' AND lease_until<=?",(job_id,now))
            task=self.db.execute("""SELECT t.resource_id,r.name,r.category FROM discovery_task t JOIN resource r ON r.id=t.resource_id
              WHERE t.job_id=? AND t.status='queued' AND t.retry_at<=? ORDER BY t.resource_id LIMIT 1""",(job_id,now)).fetchone()
            if not task:
                retry=self.db.execute("SELECT min(retry_at) FROM discovery_task WHERE job_id=? AND status='queued'",(job_id,)).fetchone()[0]
                result={"id":job_id,"status":"queued"}
                if retry and retry>now:
                    result["retry_at"]=retry
                return result
            rid,name,category=task
            self.db.execute("UPDATE discovery_task SET status='running',lease_token=?,lease_until=? WHERE job_id=? AND resource_id=?",(lease,now+120,job_id,rid))
        try:
            result=discover(self.service,token,name,category,reader)
            state="completed"
            retry=0
        except RateLimited as error:
            result={"error":"GitHub rate limit","retry_at":error.retry_at}
            state="queued"
            retry=error.retry_at
        except (URLError,ValueError,KeyError,TypeError,TimeoutError,PermissionError):
            result={"error":"Metadata unavailable or invalid"}
            state="failed"
            retry=0
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            changed=self.db.execute("UPDATE discovery_task SET status=?,result=?,retry_at=?,lease_token=NULL,lease_until=0 WHERE job_id=? AND resource_id=? AND status='running' AND lease_token=? AND lease_until>?",(state,json.dumps(result),retry,job_id,rid,lease,time.time())).rowcount
            if not changed:
                status=self.db.execute("SELECT status FROM discovery_job WHERE id=?",(job_id,)).fetchone()[0]
                return {"id":job_id,"status":status,"discarded_stale_result":True}
            counts=dict(self.db.execute("SELECT status,count(*) FROM discovery_task WHERE job_id=? GROUP BY status",(job_id,)))
            status="queued" if counts.get("queued") or counts.get("running") else ("completed_with_errors" if counts.get("failed") else "completed")
            self.db.execute("UPDATE discovery_job SET status=? WHERE id=?",(status,job_id))
        reply={"id":job_id,"status":status}
        if retry:
            reply["retry_at"]=retry
        return reply
    def cancel(self,token,job_id):
        self.admin(token)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            result=self.db.execute("UPDATE discovery_job SET status='cancelled' WHERE id=? AND status='queued'",(job_id,))
            if result.rowcount!=1:
                raise ValueError("Queued job required")
            self.db.execute("UPDATE discovery_task SET status='cancelled',lease_token=NULL,lease_until=0 WHERE job_id=? AND status IN ('queued','running')",(job_id,))
        return {"id":job_id,"status":"cancelled"}
