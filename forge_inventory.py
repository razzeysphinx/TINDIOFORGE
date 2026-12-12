"""Pinned dependency declaration inventory, not a vulnerability scanner."""
import json,re
from urllib.error import HTTPError
from forge_discover import fetch,require_public
from forge_upstream import decode_file
from forge_lockfiles import parse_npm,parse_pipfile,parse_cargo,parse_gomod,parse_nuget,sbom,unique_keys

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
        if reader is fetch:
            require_public(name)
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
                parsed=json.loads(source,object_pairs_hook=unique_keys)
                if not isinstance(parsed,dict):
                    raise ValueError("Invalid dependency manifest root")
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
            self.db.execute("BEGIN IMMEDIATE")
            previous=self.get(token,resource_id,sha)
            if previous["status"]=="scanned":
                for key in ("lockfile","python_lockfile","cargo_lockfile","nuget_lockfile","go_manifest"):
                    if key in previous["result"]:
                        result[key]=previous["result"][key]
            self.db.execute("INSERT INTO dependency_inventory(resource_id,sha,result) VALUES (?,?,?) ON CONFLICT(resource_id,sha) DO UPDATE SET result=excluded.result,checked_at=CURRENT_TIMESTAMP",(resource_id,sha,json.dumps(result)))
        return result
    def lockfile(self,token,resource_id,sha,reader=fetch,kind="npm"):
        _,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        row=self.db.execute("SELECT name FROM resource JOIN version ON resource.id=version.resource_id WHERE resource.id=? AND sha=?",(resource_id,sha)).fetchone()
        if not row:
            raise LookupError("Unknown resource version")
        old=self.get(token,resource_id,sha)
        if old["status"]!="scanned":
            raise ValueError("Read dependency declarations first")
        if reader is fetch:
            require_public(row[0])
        if kind not in {"npm","pipfile","cargo","nuget"}:
            raise ValueError("Unsupported lockfile kind")
        path={"npm":"package-lock.json","pipfile":"Pipfile.lock","cargo":"Cargo.lock","nuget":"packages.lock.json"}[kind]
        data=reader("/repos/"+row[0]+"/contents/"+path+"?ref="+sha)
        if data.get("path")!=path:
            raise ValueError("Lockfile path mismatch")
        lock={"npm":parse_npm,"pipfile":parse_pipfile,"cargo":parse_cargo,"nuget":parse_nuget}[kind](decode_file(data,524288))
        # Fetch outside the transaction, merge into the latest inventory inside it.
        # A concurrent scan of another ecosystem must not disappear.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            latest=self.get(token,resource_id,sha)
            if latest["status"]!="scanned":
                raise ValueError("Dependency inventory no longer available")
            result=latest["result"]
            result[{"npm":"lockfile","pipfile":"python_lockfile","cargo":"cargo_lockfile","nuget":"nuget_lockfile"}[kind]]=lock
            self.db.execute("UPDATE dependency_inventory SET result=?,checked_at=CURRENT_TIMESTAMP WHERE resource_id=? AND sha=?",(json.dumps(result),resource_id,sha))
        return lock
    def go_manifest(self,token,resource_id,sha,reader=fetch):
        _,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        row=self.db.execute("SELECT name FROM resource JOIN version ON resource.id=version.resource_id WHERE resource.id=? AND sha=?",(resource_id,sha)).fetchone()
        if not row:
            raise LookupError("Unknown resource version")
        if self.get(token,resource_id,sha)["status"]!="scanned":
            raise ValueError("Read dependency declarations first")
        if reader is fetch:
            require_public(row[0])
        data=reader("/repos/"+row[0]+"/contents/go.mod?ref="+sha)
        if data.get("path")!="go.mod":
            raise ValueError("Go manifest path mismatch")
        manifest=parse_gomod(decode_file(data,65536))
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            latest=self.get(token,resource_id,sha)
            if latest["status"]!="scanned":
                raise ValueError("Dependency inventory no longer available")
            result=latest["result"]
            result["go_manifest"]=manifest
            self.db.execute("UPDATE dependency_inventory SET result=?,checked_at=CURRENT_TIMESTAMP WHERE resource_id=? AND sha=?",(json.dumps(result),resource_id,sha))
        return manifest
    def compare(self,token,resource_id,from_sha,to_sha):
        self.service.auth.identity(token)
        if type(resource_id) is not int or not 1<=resource_id<=2**63-1 or any(not isinstance(sha,str) or not re.fullmatch(r"[a-f0-9]{40}",sha) for sha in (from_sha,to_sha)):
            raise ValueError("Invalid inventory comparison")
        before=self.get(token,resource_id,from_sha)
        after=self.get(token,resource_id,to_sha)
        if any(item["status"]!="scanned" for item in (before,after)):
            raise ValueError("Both pinned versions require stored dependency inventories")
        before,after=before["result"],after["result"]
        reports=[]
        for key in ("lockfile","python_lockfile","cargo_lockfile","nuget_lockfile","go_manifest"):
            left,right=before.get(key),after.get(key)
            if left is None and right is None:
                continue
            if left is None or right is None:
                reports.append({"source":key,"status":"not-comparable","from_available":left is not None,"to_available":right is not None})
                continue
            def package_versions(data):
                result={}
                for package in data["packages"]:
                    identity=(package["ecosystem"],package["name"])
                    result.setdefault(identity,set()).add(package["version"])
                return result
            old,new=package_versions(left),package_versions(right)
            changes=[]
            for ecosystem,name in sorted(set(old)|set(new)):
                identity=(ecosystem,name)
                a,b=old.get(identity,set()),new.get(identity,set())
                if a!=b:
                    changes.append({"ecosystem":ecosystem,"name":name,"from_versions":sorted(a),"to_versions":sorted(b),"change":"added-to-evidence" if not a else "absent-from-evidence" if not b else "version-set-changed"})
            def gaps(data):
                return len(data.get("unresolved",[]))+len(data.get("unresolved_edges",[]))
            reports.append({"source":key,"status":"compared","from_sha256":left["sha256"],"to_sha256":right["sha256"],"from_unresolved":gaps(left),"to_unresolved":gaps(right),"changes":changes})
        return {"resource_id":resource_id,"from_sha":from_sha,"to_sha":to_sha,"sources":reports,"scope":"Stored package identity evidence only. Missing evidence is not an uninstall; version sets are not upgrade direction, resolved build selection, graph diffs or security findings."}

    def sbom(self,token,resource_id,sha):
        inventory=self.get(token,resource_id,sha)
        if inventory["status"]!="scanned" or not any(k in inventory["result"] for k in ("lockfile","python_lockfile","cargo_lockfile","nuget_lockfile")):
            raise ValueError("Read a supported pinned lockfile first")
        name=self.db.execute("SELECT name FROM resource WHERE id=?",(resource_id,)).fetchone()[0]
        return sbom(name,sha,inventory["result"].get("lockfile"),inventory["result"].get("python_lockfile"),inventory["result"].get("cargo_lockfile"),inventory["result"].get("nuget_lockfile"))
    def get(self,token,resource_id,sha):
        self.service.auth.identity(token)
        row=self.db.execute("SELECT result,checked_at FROM dependency_inventory WHERE resource_id=? AND sha=?",(resource_id,sha)).fetchone()
        return {"status":"scanned","result":json.loads(row[0]),"checked_at":row[1]} if row else {"status":"not-scanned"}
