"""Read-only npm lockfile v2/v3 inventory and CycloneDX 1.6 document."""
import json,re,hashlib
from urllib.parse import quote
NAME=re.compile(r"(?:@[a-z0-9._-]+/)?[a-z0-9._-]+")
VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?")
def parse_npm(source):
    doc=json.loads(source)
    if not isinstance(doc,dict) or doc.get("lockfileVersion") not in (2,3) or not isinstance(doc.get("packages"),dict):
        raise ValueError("Only npm lockfile versions 2 and 3 supported")
    packages=doc["packages"]
    if len(packages)>2000:
        raise ValueError("Lockfile exceeds 2000 entries")
    rows=[]
    unresolved=[]
    for path,entry in sorted(packages.items()):
        if path=="":
            continue
        if not isinstance(entry,dict):
            raise ValueError("Invalid lockfile entry")
        name=path.rsplit("node_modules/",1)[-1]
        version=entry.get("version","")
        if not path.startswith("node_modules/") or not NAME.fullmatch(name) or not isinstance(version,str) or not VERSION.fullmatch(version) or entry.get("link") or entry.get("name",name)!=name:
            unresolved.append({"path":path,"reason":"Non-registry, workspace, alias or unversioned entry"})
            continue
        resolved=entry.get("resolved","")
        if not isinstance(resolved,str) or (resolved and not resolved.startswith("https://registry.npmjs.org/")):
            unresolved.append({"path":path,"reason":"Nonstandard registry or source"})
            continue
        rows.append({"ecosystem":"npm","name":name,"version":version,"path":path,"dev":entry.get("dev") is True})
    return {"status":"read","lockfile_version":doc["lockfileVersion"],"packages":rows,"unresolved":unresolved,"sha256":hashlib.sha256(source.encode()).hexdigest()}

def sbom(repository,sha,lock):
    rows=lock["packages"]
    components=[]
    for name,version in sorted({(p["name"],p["version"]) for p in rows}):
        purl="pkg:npm/"+quote(name,safe="/")+"@"+quote(version,safe="")
        components.append({"type":"library","name":name,"version":version,"purl":purl,"bom-ref":purl})
    return {"bomFormat":"CycloneDX","specVersion":"1.6","version":1,"metadata":{"component":{"type":"application","name":repository,"version":sha},"properties":[{"name":"forge:scope","value":"npm package-lock v2/v3 registry entries; unresolved entries excluded; no dependency graph"},{"name":"forge:unresolved-count","value":str(len(lock["unresolved"]))},{"name":"forge:lockfile-sha256","value":lock["sha256"]}]},"components":components}
