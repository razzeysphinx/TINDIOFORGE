"""Bounded OSV advisory checks for exact direct dependency declarations."""
import json
import re
from urllib.request import Request,build_opener
from forge_discover import NoRedirect
from forge_inventory import Inventory

LIMIT=100
NPM_NAME=re.compile(r"(?:@[a-z0-9._-]+/)?[a-z0-9._-]+")
NPM_VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?")
PYPI_PIN=re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*==\s*([0-9][0-9A-Za-z.+!-]*)")
def extract(inventory):
    exact=set()
    unresolved=[]
    manifests=inventory["manifests"]
    npm=manifests.get("package.json",{})
    if npm.get("status")=="read":
        for group,entries in npm["declared"].items():
            for name,version in entries.items():
                if NPM_NAME.fullmatch(name) and NPM_VERSION.fullmatch(version):
                    exact.add(("npm",name,version))
                else:
                    unresolved.append({"ecosystem":"npm","name":name,"declaration":version})
    py=manifests.get("requirements.txt",{})
    if py.get("status")=="read":
        for line in py["declared"]:
            m=PYPI_PIN.fullmatch(line)
            if m:
                exact.add(("PyPI",re.sub(r"[-_.]+","-",m[1]).lower(),m[2]))
            else:
                unresolved.append({"ecosystem":"PyPI","declaration":line})
    lock=inventory.get('lockfile')
    if lock:
        exact.update((p['ecosystem'],p['name'],p['version']) for p in lock['packages'])
        unresolved.extend(dict(item,ecosystem='npm') for item in lock['unresolved'])
    if len(exact)>LIMIT:
        raise ValueError("Too many exact versions for a bounded scan (maximum 100)")
    return sorted(exact),unresolved

def query_osv(queries):
    body=json.dumps({"queries":queries}).encode()
    req=Request("https://api.osv.dev/v1/querybatch",data=body,headers={"Content-Type":"application/json","User-Agent":"TINDIOFORGE"},method="POST")
    with build_opener(NoRedirect()).open(req,timeout=15) as response:
        raw=response.read(1048577)
        if len(raw)>1048576:
            raise ValueError("OSV response exceeds limit")
        result=json.loads(raw)
    return result

class Vulnerabilities:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.inventory=Inventory(service)
        self.db.execute("""CREATE TABLE IF NOT EXISTS vulnerability_report(
          resource_id INTEGER NOT NULL,sha TEXT NOT NULL,result TEXT NOT NULL,
          checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(resource_id,sha),
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
    def scan(self,token,resource_id,sha,reader=query_osv):
        _,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        inventory=self.inventory.get(token,resource_id,sha)
        if inventory["status"]!="scanned":
            raise ValueError("Read dependency declarations first")
        exact,unresolved=extract(inventory["result"])
        queries=[{"package":{"ecosystem":e,"name":n},"version":v} for e,n,v in exact]
        response=reader(queries) if queries else {"results":[]}
        rows=response.get("results")
        if not isinstance(rows,list) or len(rows)!=len(queries):
            raise ValueError("Invalid OSV result count")
        results=[]
        for (e,n,v),row in zip(exact,rows):
            if not isinstance(row,dict):
                raise ValueError("Invalid OSV result")
            if row.get("next_page_token"):
                raise ValueError("OSV results paginated; complete scan not available")
            vulns=row.get("vulns",[])
            if not isinstance(vulns,list) or any(not isinstance(x,dict) or not isinstance(x.get("id"),str) for x in vulns):
                raise ValueError("Invalid advisory list")
            results.append({"ecosystem":e,"name":n,"version":v,"advisories":sorted(set(x["id"] for x in vulns))})
        lock=inventory["result"].get("lockfile")
        report={"source":"OSV querybatch","lockfile_sha256":lock["sha256"] if lock else None,"scope":"Exact direct declarations and supported pinned npm lockfile entries; no completeness or security certification" if lock else "Exact direct declared versions only; no transitive resolution or security certification","results":results,"unresolved":unresolved,"queried":len(queries),"matches":sum(bool(r["advisories"]) for r in results),"coverage":"partial" if unresolved or not queries else ("npm-lockfile-and-direct" if lock else "direct-exact-only")}
        with self.db:
            self.db.execute("INSERT INTO vulnerability_report(resource_id,sha,result) VALUES (?,?,?) ON CONFLICT(resource_id,sha) DO UPDATE SET result=excluded.result,checked_at=CURRENT_TIMESTAMP",(resource_id,sha,json.dumps(report)))
        return report
    def get(self,token,resource_id,sha):
        self.service.auth.identity(token)
        row=self.db.execute("SELECT result,checked_at FROM vulnerability_report WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
        return {"status":"scanned","result":json.loads(row[0]),"checked_at":row[1]} if row else {"status":"not-scanned"}
