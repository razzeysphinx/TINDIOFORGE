"""Bounded OSV advisory checks for exact direct dependency declarations."""
import json
import re
from forge_fingerprint import fingerprint
from urllib.request import Request,build_opener
from forge_discover import NoRedirect,require_public
from forge_inventory import Inventory
from forge_lockfiles import valid_npm_name,valid_semver

LIMIT=100
NPM_NAME=re.compile(r"(?:@[a-z0-9._-]+/)?[a-z0-9._-]+")
NPM_VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?")
PYPI_PIN=re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*==\s*([0-9][0-9A-Za-z.+!-]*)")
def extract(inventory,limit=LIMIT):
    exact=set()
    unresolved=[]
    manifests=inventory["manifests"]
    npm=manifests.get("package.json",{})
    if npm.get("status")=="read":
        for group,entries in npm["declared"].items():
            for name,version in entries.items():
                if valid_npm_name(name) and valid_semver(version):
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
    python_lock=inventory.get("python_lockfile")
    if python_lock:
        exact.update((p["ecosystem"],p["name"],p["version"]) for p in python_lock["packages"])
        unresolved.extend(dict(item,ecosystem="PyPI") for item in python_lock["unresolved"])
    cargo_lock=inventory.get("cargo_lockfile")
    if cargo_lock:
        exact.update((p["ecosystem"],p["name"],p["version"]) for p in cargo_lock["packages"])
        unresolved.extend(dict(item,ecosystem="crates.io") for item in cargo_lock["unresolved"])
    nuget_lock=inventory.get("nuget_lockfile")
    if nuget_lock:
        # Source feeds are not recorded by packages.lock.json. Do not send
        # unverified package identities to a public advisory provider.
        unresolved.extend(dict(item,ecosystem="NuGet") for item in nuget_lock["unresolved"])
        unresolved.extend(dict(ecosystem="NuGet",name=p["name"],declaration=p["version"],path=p["path"],reason="Package feed unverified; excluded from OSV") for p in nuget_lock["packages"])
        unresolved.append(dict(ecosystem="NuGet",reason="Lockfile feed provenance and build selection unverified"))
    go_manifest=inventory.get("go_manifest")
    if go_manifest:
        exact.update((p["ecosystem"],p["name"],p["version"]) for p in go_manifest["packages"])
        unresolved.extend(dict(item,ecosystem="Go") for item in go_manifest["unresolved"])
        unresolved.append({"ecosystem":"Go","reason":"Declared minimum versions only; workspace and selected build list not resolved"})
    if len(exact)>limit:
        raise ValueError("Exact versions exceed scan limit")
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

def lookup(exact,reader):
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
    return results

def make_report(inventory,results,unresolved):
    lock=inventory.get("lockfile")
    python_lock=inventory.get("python_lockfile")
    cargo_lock=inventory.get("cargo_lockfile")
    # Package identity coverage and dependency graph coverage are distinct.
    # Recompute from the frozen inventory, including jobs queued before this release.
    graph_gaps=[]
    for ecosystem,data in (("npm",lock),("crates.io",cargo_lock),("NuGet",inventory.get("nuget_lockfile"))):
        if data:
            graph_gaps.extend(dict(edge,ecosystem=ecosystem,reason=edge.get("reason","Unresolved dependency edge")) for edge in data.get("unresolved_edges",[]))
    graph_scope={"npm":"inferred installed paths, not semver-validated" if lock else "not inventoried",
                 "PyPI":"graph unavailable" if python_lock else "not inventoried",
                 "crates.io":"unambiguous public lockfile edges only; workspace and feature activation unresolved" if cargo_lock else "not inventoried",
                 "Go":"declared minimum versions only" if inventory.get("go_manifest") else "not inventoried",
                 "NuGet":"declared same-target edges; feed and restore selection unverified; not queried" if inventory.get("nuget_lockfile") else "not inventoried"}
    return {"nuget_lockfile_sha256":inventory.get("nuget_lockfile",{}).get("sha256"),"graph_scope":graph_scope,"unresolved_edges":graph_gaps,"go_manifest_sha256":inventory.get("go_manifest",{}).get("sha256"),"cargo_lockfile_sha256":cargo_lock["sha256"] if cargo_lock else None,"python_lockfile_sha256":python_lock["sha256"] if python_lock else None,"source":"OSV querybatch","inventory_sha256":fingerprint(inventory),"lockfile_sha256":lock["sha256"] if lock else None,"scope":"Exact direct declarations and supported pinned lockfile entries; no completeness or security certification" if lock or python_lock or cargo_lock else "Exact direct declared versions only; no transitive resolution or security certification","results":results,"unresolved":unresolved,"queried":len(results),"matches":sum(bool(r["advisories"]) for r in results),"coverage":"partial" if unresolved or graph_gaps or not results else ("multi-lockfile-and-direct" if sum(x is not None for x in (lock,python_lock,cargo_lock))>1 else "cargo-lockfile-and-direct" if cargo_lock else "python-lockfile-and-direct" if python_lock else "npm-lockfile-and-direct" if lock else "direct-exact-only")}

class Vulnerabilities:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.inventory=Inventory(service)
        self.db.execute("""CREATE TABLE IF NOT EXISTS vulnerability_report(
          resource_id INTEGER NOT NULL,sha TEXT NOT NULL,result TEXT NOT NULL,
          checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(resource_id,sha),
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS advisory_scan(
          id INTEGER PRIMARY KEY,resource_id INTEGER NOT NULL,sha TEXT NOT NULL,
          owner TEXT NOT NULL REFERENCES account(username),inventory TEXT NOT NULL,
          exact TEXT NOT NULL,unresolved TEXT NOT NULL,results TEXT NOT NULL,
          status TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
    def public(self,resource_id):
        name=self.db.execute("SELECT name FROM resource WHERE id=?",(resource_id,)).fetchone()
        if not name:
            raise LookupError("Resource unavailable")
        require_public(name[0])
    def store(self,resource_id,sha,report):
        self.db.execute("INSERT INTO vulnerability_report(resource_id,sha,result) VALUES (?,?,?) ON CONFLICT(resource_id,sha) DO UPDATE SET result=excluded.result,checked_at=CURRENT_TIMESTAMP",(resource_id,sha,json.dumps(report)))
    def admin(self,token):
        owner,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        return owner
    def start(self,token,resource_id,sha):
        owner=self.admin(token)
        current=self.inventory.get(token,resource_id,sha)
        if current["status"]!="scanned":
            raise ValueError("Read dependency inventory first")
        inv=current["result"]
        exact,unresolved=extract(inv,2000)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            prior=self.db.execute("SELECT id FROM advisory_scan WHERE resource_id=? AND sha=? AND status='queued' ORDER BY id DESC LIMIT 1",(resource_id,sha)).fetchone()
            if prior:
                return self.status(token,prior[0])
            job=self.db.execute("INSERT INTO advisory_scan(resource_id,sha,owner,inventory,exact,unresolved,results,status) VALUES (?,?,?,?,?,?,?,'queued')",(resource_id,sha,owner,json.dumps(inv),json.dumps(exact),json.dumps(unresolved),"[]")).lastrowid
        return self.status(token,job)
    def row(self,token,job):
        self.admin(token)
        row=self.db.execute("SELECT resource_id,sha,inventory,exact,unresolved,results,status FROM advisory_scan WHERE id=?",(job,)).fetchone()
        if not row:
            raise LookupError("Scan unavailable")
        return row
    def status(self,token,job):
        rid,sha,inv,exact,unresolved,results,status=self.row(token,job)
        results=json.loads(results)
        return {"id":job,"resource_id":rid,"sha":sha,"status":status,"processed":len(results),"total":len(json.loads(exact)),"matches_so_far":sum(bool(r["advisories"]) for r in results)}
    def step(self,token,job,reader=query_osv):
        rid,sha,inv,exact,unresolved,results,status=self.row(token,job)
        if status!="queued":
            return self.status(token,job)
        inv,exact,unresolved,results=map(json.loads,(inv,exact,unresolved,results))
        current=self.inventory.get(token,rid,sha)
        if current["status"]!="scanned" or fingerprint(current["result"])!=fingerprint(inv):
            with self.db:
                self.db.execute("UPDATE advisory_scan SET status='stale' WHERE id=?",(job,))
            return self.status(token,job)
        batch=exact[len(results):len(results)+LIMIT]
        if reader is query_osv and batch:
            self.public(rid)
        additions=lookup(batch,reader)
        # Network errors leave the cursor unchanged; explicit next step retries safely.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            latest=self.inventory.get(token,rid,sha)
            if latest["status"]!="scanned" or fingerprint(latest["result"])!=fingerprint(inv):
                self.db.execute("UPDATE advisory_scan SET status='stale' WHERE id=? AND status='queued'",(job,))
                return self.status(token,job)
            # Compare cursor inside a write transaction before publishing.
            row=self.db.execute("SELECT results,status FROM advisory_scan WHERE id=?",(job,)).fetchone()
            if row[1]!="queued" or len(json.loads(row[0]))!=len(results):
                return self.status(token,job)
            results+=additions
            done=len(results)==len(exact)
            self.db.execute("UPDATE advisory_scan SET results=?,status=? WHERE id=?",(json.dumps(results),"completed" if done else "queued",job))
            if done:
                self.store(rid,sha,make_report(inv,results,unresolved))
        return self.status(token,job)
    def cancel(self,token,job):
        self.admin(token)
        with self.db:
            if self.db.execute("UPDATE advisory_scan SET status='cancelled' WHERE id=? AND status='queued'",(job,)).rowcount!=1:
                raise ValueError("Queued scan required")
        return self.status(token,job)
    def scan(self,token,resource_id,sha,reader=query_osv):
        _,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        inventory=self.inventory.get(token,resource_id,sha)
        if inventory["status"]!="scanned":
            raise ValueError("Read dependency declarations first")
        exact,unresolved=extract(inventory["result"])
        if reader is query_osv:
            self.public(resource_id)
        results=lookup(exact,reader)
        report=make_report(inventory["result"],results,unresolved)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            latest=self.inventory.get(token,resource_id,sha)
            if latest["status"]!="scanned" or fingerprint(latest["result"])!=report["inventory_sha256"]:
                raise ValueError("Inventory changed during advisory scan")
            self.store(resource_id,sha,report)
        return report
    def get(self,token,resource_id,sha):
        self.service.auth.identity(token)
        row=self.db.execute("SELECT result,checked_at FROM vulnerability_report WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
        return {"status":"scanned","result":json.loads(row[0]),"checked_at":row[1]} if row else {"status":"not-scanned"}
