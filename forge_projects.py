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
        self.db.execute("CREATE TABLE IF NOT EXISTS project_archive(project_id INTEGER PRIMARY KEY REFERENCES project(id), archived_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO project_history SELECT id,revision,brief FROM project")
    def history(self, token, project_id):
        owner,_=self.service.auth.identity(token)
        return [dict(revision=r,brief=json.loads(b)) for r,b in self.db.execute("SELECT h.revision,h.brief FROM project_history h JOIN project p ON p.id=h.project_id WHERE p.owner=? AND p.id=? ORDER BY h.revision DESC",(owner,project_id))]
    def history_page(self,token,project_id,limit=50,offset=0):
        owner,_=self.service.auth.identity(token)
        if type(project_id) is not int or not 1<=project_id<=2**63-1 or type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=5000000:
            raise ValueError("Invalid revision page")
        if not self.db.execute("SELECT 1 FROM project WHERE owner=? AND id=?",(owner,project_id)).fetchone():
            raise ValueError("Project unavailable")
        total=self.db.execute("SELECT count(*) FROM project_history WHERE project_id=?",(project_id,)).fetchone()[0]
        rows=self.db.execute("SELECT revision,json_extract(brief,'$.name') FROM project_history WHERE project_id=? ORDER BY revision DESC LIMIT ? OFFSET ?",(project_id,limit,offset))
        return {"total":total,"rows":[dict(revision=r,name=n) for r,n in rows]}

    def _revision(self,owner,project_id,revision):
        if type(project_id) is not int or type(revision) is not int or not 1<=project_id<=2**63-1 or not 1<=revision<=2**63-1:
            raise ValueError("Invalid revision identity")
        row=self.db.execute("SELECT h.brief FROM project_history h JOIN project p ON p.id=h.project_id WHERE p.owner=? AND p.id=? AND h.revision=?",(owner,project_id,revision)).fetchone()
        if not row:
            raise ValueError("Revision unavailable")
        return json.loads(row[0])

    def compare(self,token,project_id,from_revision,to_revision):
        owner,_=self.service.auth.identity(token)
        before=self._revision(owner,project_id,from_revision)
        after=self._revision(owner,project_id,to_revision)
        changes=[]
        for key in sorted(set(before)|set(after)):
            if key not in before:
                changes.append({"field":key,"change":"added"})
            elif key not in after:
                changes.append({"field":key,"change":"removed"})
            elif before[key]!=after[key]:
                changes.append({"field":key,"change":"changed"})
        return {"from_revision":from_revision,"to_revision":to_revision,"changes":changes}

    def test_saved_application(self,token,project_id,project_revision,suite_id,suite_revision):
        from forge_application import ScenarioSuites,normalize,scenario_report
        owner,_=self.service.auth.identity(token)
        if not ScenarioSuites.valid_id(suite_revision):
            raise ValueError("Invalid suite revision")
        brief=self._revision(owner,project_id,project_revision)
        suite=ScenarioSuites(self.service).read(token,suite_id)
        if suite["revision"]!=suite_revision:
            raise ValueError("Suite revision conflict; refresh and select again")
        application=normalize(brief.get("application"),brief["items"])
        if application is None or application["currency"]!=suite["currency"]:
            raise ValueError("Saved revision requires an estimate application matching the suite currency")
        return {"project_id":project_id,"project_revision":project_revision,"suite_id":suite_id,"suite_revision":suite_revision,"suite_name":suite["name"],**scenario_report(application,suite["cases"])}

    def restore(self, token, project_id, revision, target_revision):
        owner,_=self.service.auth.identity(token)
        return self.save(token,self._revision(owner,project_id,target_revision),project_id,revision)
    def save(self, token, brief, project_id=None, revision=None):
        owner,_=self.service.auth.identity(token)
        assemble(self.service,token,brief)
        payload=json.dumps(brief,ensure_ascii=False)
        with self.db:
            if project_id is None:
                pid=self.db.execute("INSERT INTO project(owner,brief) VALUES (?,?)",(owner,payload)).lastrowid
                self.db.execute("INSERT INTO project_history VALUES (?,?,?)",(pid,1,payload))
                return {"id":pid,"revision":1}
            result=self.db.execute("UPDATE project SET brief=?,revision=revision+1 WHERE id=? AND owner=? AND revision=? AND NOT EXISTS (SELECT 1 FROM project_archive WHERE project_id=project.id)",(payload,project_id,owner,revision))
            if result.rowcount!=1:
                raise ValueError("Project unavailable or revision conflict")
            self.db.execute("INSERT INTO project_history VALUES (?,?,?)",(project_id,revision+1,payload))
            return {"id":project_id,"revision":revision+1}
    def duplicate(self,token,project_id,revision,name):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=100:
            raise ValueError("Copy name required")
        row=self.db.execute("SELECT brief FROM project WHERE id=? AND owner=? AND revision=? AND NOT EXISTS (SELECT 1 FROM project_archive WHERE project_id=project.id)",(project_id,owner,revision)).fetchone()
        if not row:
            raise ValueError("Project unavailable or revision conflict")
        brief=json.loads(row[0])
        brief["name"]=name.strip()
        return self.save(token,brief)
    def set_archived(self,token,project_id,revision,archived):
        owner,_=self.service.auth.identity(token)
        if type(project_id) is not int or type(revision) is not int or type(archived) is not bool:
            raise ValueError("Invalid archive operation")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT brief,revision FROM project WHERE id=? AND owner=?",(project_id,owner)).fetchone()
            if not row or row[1]!=revision:
                raise ValueError("Project unavailable or revision conflict")
            exists=self.db.execute("SELECT 1 FROM project_archive WHERE project_id=?",(project_id,)).fetchone()
            if bool(exists)==archived:
                raise ValueError("Archive state already changed")
            if archived:
                self.db.execute("INSERT INTO project_archive(project_id) VALUES (?)",(project_id,))
            else:
                self.db.execute("DELETE FROM project_archive WHERE project_id=?",(project_id,))
            self.db.execute("UPDATE project SET revision=revision+1 WHERE id=?",(project_id,))
            self.db.execute("INSERT INTO project_history VALUES (?,?,?)",(project_id,revision+1,row[0]))
        return {"id":project_id,"revision":revision+1,"archived":archived}
    def list(self, token, archived=False):
        owner,_=self.service.auth.identity(token)
        if type(archived) is not bool:
            raise ValueError("Invalid archive filter")
        return [dict(id=i,brief=json.loads(b),revision=r) for i,b,r in self.db.execute("SELECT id,brief,revision FROM project WHERE owner=? AND EXISTS (SELECT 1 FROM project_archive WHERE project_id=project.id)=? ORDER BY id",(owner,int(archived)))]
