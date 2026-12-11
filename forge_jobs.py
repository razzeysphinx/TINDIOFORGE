"""Persistent bounded local discovery jobs. No daemon or external scheduling."""
import json
import time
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
    def step(self,token,job_id,reader=fetch):
        self.admin(token)
        row=self.db.execute("SELECT status FROM discovery_job WHERE id=?",(job_id,)).fetchone()
        if not row:
            raise LookupError("Job unavailable")
        if row[0] in ("completed","completed_with_errors","cancelled"):
            return {"id":job_id,"status":row[0]}
        # One task per request: bounded API usage and resumable after process exit.
        task=self.db.execute("SELECT t.resource_id,r.name,r.category,t.result FROM discovery_task t JOIN resource r ON r.id=t.resource_id WHERE t.job_id=? AND t.status='queued' ORDER BY t.resource_id LIMIT 1",(job_id,)).fetchone()
        if task:
            rid,name,category,previous=task
            if previous:
                retry=json.loads(previous).get('retry_at',0)
                if retry>time.time():
                    return {'id':job_id,'status':'queued','retry_at':retry}
            try:
                result=discover(self.service,token,name,category,reader)
                state="completed"
            except RateLimited as error:
                with self.db:
                    self.db.execute("UPDATE discovery_task SET result=? WHERE job_id=? AND resource_id=?",(json.dumps({"error":"GitHub rate limit","retry_at":error.retry_at}),job_id,rid))
                return {"id":job_id,"status":"queued","retry_at":error.retry_at}
            except (URLError,ValueError,KeyError,TypeError,TimeoutError):
                result={"error":"Metadata unavailable or invalid"}
                state="failed"
            with self.db:
                self.db.execute("UPDATE discovery_task SET status=?,result=? WHERE job_id=? AND resource_id=?",(state,json.dumps(result),job_id,rid))
        counts=dict(self.db.execute("SELECT status,count(*) FROM discovery_task WHERE job_id=? GROUP BY status",(job_id,)))
        state="queued" if counts.get("queued") else ("completed_with_errors" if counts.get("failed") else "completed")
        with self.db:
            self.db.execute("UPDATE discovery_job SET status=? WHERE id=?",(state,job_id))
        return {"id":job_id,"status":state}
    def cancel(self,token,job_id):
        self.admin(token)
        with self.db:
            result=self.db.execute("UPDATE discovery_job SET status='cancelled' WHERE id=? AND status='queued'",(job_id,))
            if result.rowcount!=1:
                raise ValueError("Queued job required")
            self.db.execute("UPDATE discovery_task SET status='cancelled' WHERE job_id=? AND status='queued'",(job_id,))
        return {"id":job_id,"status":"cancelled"}
