"""Account-owned website projects with optimistic revision checks."""
import json
from forge_generate import generate

class Projects:
    def __init__(self, service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS project(
          id INTEGER PRIMARY KEY, owner TEXT NOT NULL REFERENCES account(username),
          brief TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1)""")
    def save(self, token, brief, project_id=None, revision=None):
        owner,_=self.service.auth.identity(token)
        generate(**brief)
        payload=json.dumps(brief,ensure_ascii=False)
        with self.db:
            if project_id is None:
                return {"id":self.db.execute("INSERT INTO project(owner,brief) VALUES (?,?)",(owner,payload)).lastrowid,"revision":1}
            result=self.db.execute("UPDATE project SET brief=?,revision=revision+1 WHERE id=? AND owner=? AND revision=?",(payload,project_id,owner,revision))
            if result.rowcount!=1:
                raise ValueError("Project unavailable or revision conflict")
            return {"id":project_id,"revision":revision+1}
    def list(self, token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,brief=json.loads(b),revision=r) for i,b,r in self.db.execute("SELECT id,brief,revision FROM project WHERE owner=? ORDER BY id",(owner,))]
