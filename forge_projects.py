"""Account-owned website projects with optimistic revision checks."""
import json
from forge_assembly import assemble

class Projects:
    def __init__(self, service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS project(
          id INTEGER PRIMARY KEY, owner TEXT NOT NULL REFERENCES account(username),
          brief TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS project_history(
          project_id INTEGER NOT NULL REFERENCES project(id), revision INTEGER NOT NULL,
          brief TEXT NOT NULL, PRIMARY KEY(project_id,revision))""")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO project_history SELECT id,revision,brief FROM project")
    def history(self, token, project_id):
        owner,_=self.service.auth.identity(token)
        return [dict(revision=r,brief=json.loads(b)) for r,b in self.db.execute("SELECT h.revision,h.brief FROM project_history h JOIN project p ON p.id=h.project_id WHERE p.owner=? AND p.id=? ORDER BY h.revision DESC",(owner,project_id))]
    def restore(self, token, project_id, revision, target_revision):
        history=self.history(token,project_id)
        for entry in history:
            if entry["revision"]==target_revision:
                return self.save(token,entry["brief"],project_id,revision)
        raise ValueError("Revision unavailable")
    def save(self, token, brief, project_id=None, revision=None):
        owner,_=self.service.auth.identity(token)
        assemble(self.service,token,brief)
        payload=json.dumps(brief,ensure_ascii=False)
        with self.db:
            if project_id is None:
                pid=self.db.execute("INSERT INTO project(owner,brief) VALUES (?,?)",(owner,payload)).lastrowid
                self.db.execute("INSERT INTO project_history VALUES (?,?,?)",(pid,1,payload))
                return {"id":pid,"revision":1}
            result=self.db.execute("UPDATE project SET brief=?,revision=revision+1 WHERE id=? AND owner=? AND revision=?",(payload,project_id,owner,revision))
            if result.rowcount!=1:
                raise ValueError("Project unavailable or revision conflict")
            self.db.execute("INSERT INTO project_history VALUES (?,?,?)",(project_id,revision+1,payload))
            return {"id":project_id,"revision":revision+1}
    def duplicate(self,token,project_id,revision,name):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=100:
            raise ValueError("Copy name required")
        row=self.db.execute("SELECT brief FROM project WHERE id=? AND owner=? AND revision=?",(project_id,owner,revision)).fetchone()
        if not row:
            raise ValueError("Project unavailable or revision conflict")
        brief=json.loads(row[0])
        brief["name"]=name.strip()
        return self.save(token,brief)
    def list(self, token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,brief=json.loads(b),revision=r) for i,b,r in self.db.execute("SELECT id,brief,revision FROM project WHERE owner=? ORDER BY id",(owner,))]
