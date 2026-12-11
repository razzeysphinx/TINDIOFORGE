"""Pinned dependency declaration inventory, not a vulnerability scanner."""
import json
from urllib.error import HTTPError
from forge_discover import fetch
from forge_upstream import decode_file

class Inventory:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS dependency_inventory(
          resource_id INTEGER NOT NULL,sha TEXT NOT NULL,result TEXT NOT NULL,
          checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(resource_id,sha),
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
    def scan(self,token,resource_id,sha,reader=fetch):
        _,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        row=self.db.execute("SELECT name FROM resource JOIN version ON resource.id=version.resource_id WHERE resource.id=? AND sha=?",(resource_id,sha)).fetchone()
        if not row:
            raise LookupError("Unknown resource version")
        name=row[0]
        result={"manifests":{},"note":"Declared dependencies only; no execution, resolution or vulnerability assessment"}
        for path in ("package.json","requirements.txt"):
            try:
                data=reader("/repos/"+name+"/contents/"+path+"?ref="+sha)
            except HTTPError as error:
                if error.code!=404:
                    raise
                result["manifests"][path]={"status":"not-found"}
                continue
            if data.get("path")!=path:
                raise ValueError("Manifest path mismatch")
            source=decode_file(data,65536)
            if path=="package.json":
                parsed=json.loads(source)
                deps={}
                for key in ("dependencies","devDependencies","peerDependencies","optionalDependencies"):
                    value=parsed.get(key,{})
                    if not isinstance(value,dict) or any(not isinstance(v,str) for v in value.values()):
                        raise ValueError("Invalid dependency manifest")
                    deps[key]=value
            else:
                deps=[line.strip() for line in source.splitlines() if line.strip() and not line.lstrip().startswith("#")]
            result["manifests"][path]={"status":"read","declared":deps}
        with self.db:
            self.db.execute("INSERT INTO dependency_inventory(resource_id,sha,result) VALUES (?,?,?) ON CONFLICT(resource_id,sha) DO UPDATE SET result=excluded.result,checked_at=CURRENT_TIMESTAMP",(resource_id,sha,json.dumps(result)))
        return result
    def get(self,token,resource_id,sha):
        self.service.auth.identity(token)
        row=self.db.execute("SELECT result,checked_at FROM dependency_inventory WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
        return {"status":"scanned","result":json.loads(row[0]),"checked_at":row[1]} if row else {"status":"not-scanned"}
