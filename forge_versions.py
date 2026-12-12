"""Explicit active approved-version selection with append-only activation history."""
import json
from forge_fingerprint import fingerprint

class Versions:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS version_activation(
          id INTEGER PRIMARY KEY,resource_id INTEGER NOT NULL,sha TEXT NOT NULL,
          actor TEXT NOT NULL REFERENCES account(username),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
    def activate(self,token,resource_id,sha):
        actor,role=self.service.auth.identity(token)
        if role!="admin" or self.service.governance.status(resource_id,sha)!="approved":
            raise PermissionError("Admin and approved version required")
        with self.db:
            self.db.execute("INSERT INTO version_activation(resource_id,sha,actor) VALUES (?,?,?)",(resource_id,sha,actor))
        return {"resource_id":resource_id,"sha":sha}
    def active(self,resource_id):
        row=self.db.execute("SELECT sha FROM version_activation WHERE resource_id=? ORDER BY id DESC LIMIT 1",(resource_id,)).fetchone()
        return row[0] if row and self.service.governance.status(resource_id,row[0])=="approved" else None
    def manifest(self,token,resource_id,sha):
        self.service.auth.identity(token)
        row=self.db.execute("SELECT name,category,license FROM resource JOIN version ON resource.id=version.resource_id WHERE resource.id=? AND sha=?",(resource_id,sha)).fetchone()
        if not row:
            raise LookupError("Version unavailable")
        name,category,license_id=row
        def exists(table):
            return self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone() is not None
        metadata=None
        if exists("discovery_manifest"):
            record=self.db.execute("SELECT metadata,checked_at FROM discovery_manifest WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
            if record:
                metadata={"data":json.loads(record[0]),"checked_at":record[1]}
        reviews=[dict(decision=d,evidence=json.loads(e),reviewer=r,created_at=t) for d,e,r,t in self.db.execute("SELECT decision,evidence,reviewer,created_at FROM review_event WHERE resource_id=? AND sha=? ORDER BY id",(resource_id,sha))]
        fragments=[]
        if exists("upstream_fragment"):
            fragments=[dict(id=i,path=p,digest=d) for i,p,d in self.db.execute("SELECT id,path,digest FROM upstream_fragment WHERE resource_id=? AND sha=? ORDER BY id",(resource_id,sha))]
        security={"status":"not-scanned"}
        if exists("vulnerability_report"):
            report=self.db.execute("SELECT result,checked_at FROM vulnerability_report WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
            if report:
                result=json.loads(report[0])
                security={"status":"advisories-found" if result["matches"] else "no-matches-in-scanned-scope","checked_at":report[1],"coverage":result["coverage"],"matches":result["matches"],"graph_scope":result.get("graph_scope",{}),"unresolved_edge_count":len(result.get("unresolved_edges",[]))}
                if exists("dependency_inventory"):
                    inventory=self.db.execute("SELECT result FROM dependency_inventory WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
                    if inventory:
                        security["stale"]=fingerprint(json.loads(inventory[0]))!=result.get("inventory_sha256")
        if exists("advisory_scan"):
            scan=self.db.execute("SELECT id,status,exact,results FROM advisory_scan WHERE resource_id=? AND sha=? ORDER BY id DESC LIMIT 1",(resource_id,sha)).fetchone()
            if scan:
                results=json.loads(scan[3])
                security["latest_scan"]={"id":scan[0],"status":scan[1],"processed":len(results),"total":len(json.loads(scan[2])),"matches_so_far":sum(bool(r["advisories"]) for r in results)}
        return {"security":security,"id":resource_id,"repository":name,"category":category,"sha":sha,"license_hint":license_id,"status":self.service.governance.status(resource_id,sha),"active_sha":self.active(resource_id),"metadata":metadata,"reviews":reviews,"fragments":fragments}
