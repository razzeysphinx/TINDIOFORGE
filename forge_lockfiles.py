"""Read-only npm lockfile v2/v3 inventory and CycloneDX 1.6 document."""
import json,re,hashlib
import posixpath
from urllib.parse import quote
NAME=re.compile(r"(?:@[a-z0-9._-]+/)?[a-z0-9._-]+")
VERSION=re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
def valid_semver(version):
    if not isinstance(version,str) or len(version)>256:
        return False
    match=VERSION.fullmatch(version)
    if not match:
        return False
    return not any(part.isdigit() and len(part)>1 and part.startswith("0") for part in (match[4] or "").split("."))

def valid_npm_name(name):
    return isinstance(name,str) and len(name)<=214 and bool(NAME.fullmatch(name)) and all(part not in (".","..") for part in name.lstrip("@").split("/"))

MAX_GRAPH_EDGES=20000
def unique_keys(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate lockfile JSON key")
        result[key]=value
    return result

def parse_gomod(source):
    """Conservative go.mod requirements inventory, never a resolved build list."""
    if not isinstance(source,str) or len(source.encode("utf-8"))>65536:
        raise ValueError("Go manifest exceeds limit")
    requirements={}
    unresolved=[]
    block=None
    module=None
    modified=False
    def module_path(value):
        return (len(value)<=250 and bool(re.fullmatch(r"[A-Za-z0-9._~-]+(?:/[A-Za-z0-9._~-]+)+",value))
                and "." in value.split("/")[0] and all(p not in (".","..") for p in value.split("/")))
    for raw in source.splitlines():
        # Supported subset excludes quoting, block comments and nonstandard directives.
        line,_,comment=raw.partition("//")
        parts=line.split()
        if not parts:
            continue
        if block and parts==[")"]:
            block=None
            continue
        if not block:
            directive=parts.pop(0)
            if parts==["("] and directive in {"require","replace","exclude","retract","godebug","tool","ignore"}:
                block=directive
                if directive not in {"require","retract","godebug"}:
                    modified=True
                continue
        else:
            directive=block
        if directive=="module" and not block:
            if module is not None or len(parts)!=1 or not module_path(parts[0]):
                raise ValueError("Invalid Go module declaration")
            module=parts[0]
        elif directive=="require":
            if len(parts)!=2 or not module_path(parts[0]) or len(requirements)>=2000:
                raise ValueError("Invalid or oversized Go requirements")
            name,version=parts
            if name in requirements:
                raise ValueError("Duplicate Go requirement")
            requirements[name]=(version,comment.strip()=="indirect")
        elif directive in {"replace","exclude","tool","ignore"}:
            modified=True
        elif directive not in {"go","toolchain","retract","godebug"}:
            # Unknown resolution semantics must not produce exact advisory targets.
            modified=True
    if block or module is None:
        raise ValueError("Incomplete Go manifest")
    rows=[]
    for name,(version,indirect) in sorted(requirements.items()):
        exact=version.startswith("v") and valid_semver(version[1:]) and ("+" not in version or version.endswith("+incompatible"))
        if modified or not exact:
            unresolved.append(dict(name=name,declaration=version,reason="Replacement, exclusion or unsupported directive present" if modified else "Unsupported Go version"))
        else:
            rows.append(dict(ecosystem="Go",name=name,version=version,indirect=indirect))
    return dict(status="read",module=module,packages=rows,unresolved=unresolved,sha256=hashlib.sha256(source.encode()).hexdigest(),scope="Declared minimum module versions only; no public-source verification, workspace resolution, dependency graph or build selection")

def parse_npm(source):
    doc=json.loads(source,object_pairs_hook=unique_keys)
    if not isinstance(doc,dict) or type(doc.get("lockfileVersion")) is not int or doc.get("lockfileVersion") not in (2,3) or not isinstance(doc.get("packages"),dict):
        raise ValueError("Only npm lockfile versions 2 and 3 supported")
    packages=doc["packages"]
    if "" in packages and not isinstance(packages[""],dict):
        raise ValueError("Invalid root lockfile entry")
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
        if not path.startswith("node_modules/") or not all(valid_npm_name(part) for part in path[len("node_modules/"):].split("/node_modules/")) or not valid_npm_name(name) or not valid_semver(version) or entry.get("link") or entry.get("name",name)!=name:
            unresolved.append({"path":path,"reason":"Non-registry, workspace, alias or unversioned entry"})
            continue
        resolved=entry.get("resolved","")
        if not isinstance(resolved,str) or (resolved and not resolved.startswith("https://registry.npmjs.org/")):
            unresolved.append({"path":path,"reason":"Nonstandard registry or source"})
            continue
        rows.append({"ecosystem":"npm","name":name,"version":version,"path":path,"dev":entry.get("dev") is True})
    by_path={r["path"]:r for r in rows}
    edges=[]
    missing=[]
    def resolve(path,name):
        here=path
        while True:
            candidate=(here+"/" if here else "")+"node_modules/"+name
            if candidate in packages:
                return candidate if candidate in by_path else None
            if not here:
                return None
            parent=here.rsplit("/node_modules/",1)[0] if "/node_modules/" in here else ""
            here=parent
    for path in [""]+sorted(by_path):
        entry=packages.get(path,{})
        for group in ("dependencies","optionalDependencies","peerDependencies","devDependencies"):
            if group=="devDependencies" and path:
                continue
            declarations=entry.get(group,{})
            if not isinstance(declarations,dict):
                raise ValueError("Invalid lockfile dependency map")
            for name,version in declarations.items():
                if len(edges)+len(missing)>=MAX_GRAPH_EDGES:
                    raise ValueError("npm dependency graph exceeds edge limit")
                if not valid_npm_name(name) or not isinstance(version,str):
                    raise ValueError("Invalid dependency declaration")
                target=resolve(path,name)
                if target is None:
                    missing.append({"from":path or "root","name":name,"group":group})
                else:
                    edges.append({"from":path or "root","to":target,"group":group})
    return {"status":"read","lockfile_version":doc["lockfileVersion"],"packages":rows,"unresolved":unresolved,"edges":edges,"unresolved_edges":missing,"sha256":hashlib.sha256(source.encode()).hexdigest()}

def parse_pipfile(source):
    doc=json.loads(source,object_pairs_hook=unique_keys)
    if not isinstance(doc,dict) or not isinstance(doc.get("_meta"),dict) or type(doc["_meta"].get("pipfile-spec")) is not int or doc["_meta"].get("pipfile-spec")!=6:
        raise ValueError("Pipfile.lock spec 6 required")
    sources=doc["_meta"].get("sources",[])
    if not isinstance(sources,list):
        raise ValueError("Invalid Python registry sources")
    names=set()
    public=set()
    for entry in sources:
        if not isinstance(entry,dict) or not isinstance(entry.get("name"),str) or not entry["name"] or not isinstance(entry.get("url"),str) or entry["name"] in names:
            raise ValueError("Invalid or duplicate Python registry source")
        names.add(entry["name"])
        if entry["url"].rstrip("/")=="https://pypi.org/simple" and entry.get("verify_ssl") is True:
            public.add(entry["name"])
    all_public=bool(sources) and len(public)==len(sources)
    rows=[]
    unresolved=[]
    for group in ("default","develop"):
        entries=doc.get(group,{})
        if not isinstance(entries,dict) or len(entries)>2000:
            raise ValueError("Invalid lockfile group")
        canonical_names=set()
        for name,entry in entries.items():
            canonical=re.sub(r"[-_.]+","-",name).lower()
            if canonical in canonical_names:
                raise ValueError("Duplicate canonical Python package name")
            canonical_names.add(canonical)
            if not isinstance(entry,dict):
                raise ValueError("Invalid lockfile entry")
            version=entry.get("version","")
            index=entry.get("index")
            if index is not None and (not isinstance(index,str) or not index):
                raise ValueError("Invalid Python registry index")
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",name) or not isinstance(version,str) or not re.fullmatch(r"==[0-9][0-9A-Za-z.+!-]*",version) or any(k in entry for k in ("git","file","path","ref","editable","uri")) or not (index in public if index else all_public):
                unresolved.append({"path":group+"/"+name,"reason":"Non-public-index, non-exact or non-registry entry"})
                continue
            rows.append({"ecosystem":"PyPI","name":re.sub(r"[-_.]+","-",name).lower(),"version":version[2:],"path":group+"/"+name,"dev":group=="develop"})
    if len(rows)+len(unresolved)>2000:
        raise ValueError("Lockfile exceeds 2000 entries")
    return {"status":"read","lockfile_version":6,"packages":rows,"unresolved":unresolved,"sha256":hashlib.sha256(source.encode()).hexdigest()}

def parse_cargo(source):
    try:
        import tomllib
    except ImportError as exc:
        raise ValueError("Cargo.lock inventory requires Python 3.11 or newer") from exc
    doc=tomllib.loads(source)
    if type(doc.get("version")) is not int or doc.get("version") not in (3,4) or not isinstance(doc.get("package"),list) or len(doc["package"])>2000:
        raise ValueError("Cargo.lock version 3 or 4 with at most 2000 entries required")
    rows=[]
    unresolved=[]
    seen=set()
    candidates={}
    public_entries={}
    for entry in doc["package"]:
        if not isinstance(entry,dict):
            raise ValueError("Invalid Cargo entry")
        name,version=entry.get("name"),entry.get("version")
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",name) or not valid_semver(version):
            raise ValueError("Invalid Cargo package identity")
        registry=entry.get("source")
        if registry is not None and not isinstance(registry,str):
            raise ValueError("Invalid Cargo source")
        candidates.setdefault(name,[]).append(entry)
        if registry not in ("registry+https://github.com/rust-lang/crates.io-index","sparse+https://index.crates.io/"):
            unresolved.append({"path":name+"@"+version,"reason":"Workspace, git or nonstandard registry source"})
            continue
        key=name+"@"+version
        if key in seen:
            raise ValueError("Duplicate public Cargo package")
        seen.add(key)
        public_entries[key]=entry
        rows.append({"ecosystem":"crates.io","name":name,"version":version,"path":key,"dev":False})
    edges=[]
    missing=[]
    for key,entry in sorted(public_entries.items()):
        dependencies=entry.get("dependencies",[])
        if not isinstance(dependencies,list) or len(dependencies)>2000:
            raise ValueError("Invalid Cargo dependency list")
        for dependency in dependencies:
            if len(edges)+len(missing)>=MAX_GRAPH_EDGES:
                raise ValueError("Cargo dependency graph exceeds edge limit")
            if not isinstance(dependency,str) or len(dependency)>512:
                raise ValueError("Invalid Cargo dependency identity")
            match=re.fullmatch(r"([A-Za-z0-9_-]{1,64})(?: ([^ ()]+))?(?: \(([^()]+)\))?",dependency)
            if not match:
                missing.append({"from":key,"name":dependency,"reason":"Unsupported dependency identifier"})
                continue
            name,version,source_id=match.groups()
            matches=[r for r in candidates.get(name,[]) if (version is None or r["version"]==version) and (source_id is None or r.get("source")==source_id)]
            if len(matches)!=1:
                missing.append({"from":key,"name":dependency,"reason":"Ambiguous or absent locked package"})
                continue
            target=matches[0]
            target_key=target["name"]+"@"+target["version"]
            if target_key not in public_entries or public_entries[target_key] is not target:
                missing.append({"from":key,"name":dependency,"reason":"Excluded non-public dependency"})
                continue
            edges.append({"from":key,"to":target_key,"group":"locked"})
    return {"status":"read","lockfile_version":doc["version"],"packages":rows,"unresolved":unresolved,"edges":edges,"unresolved_edges":missing,"sha256":hashlib.sha256(source.encode()).hexdigest()}
def parse_nuget(source):
    """Read root packages.lock.json only; source feeds and selected build unverified."""
    doc=json.loads(source,object_pairs_hook=unique_keys)
    if not isinstance(doc,dict) or type(doc.get("version")) is not int or doc["version"] not in (1,2) or not isinstance(doc.get("dependencies"),dict) or len(doc["dependencies"])>64:
        raise ValueError("Unsupported NuGet lockfile")
    rows,unresolved,edges,missing=[],[],[],[]
    count=0
    def package_name(name):
        return isinstance(name,str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}",name))
    for framework,entries in sorted(doc["dependencies"].items()):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.,=+_/-]{0,199}",framework) or not isinstance(entries,dict):
            raise ValueError("Invalid NuGet target")
        count+=len(entries)
        if count>2000:
            raise ValueError("NuGet lockfile exceeds 2000 entries")
        seen=set()
        accepted={}
        for name,entry in sorted(entries.items()):
            if not package_name(name) or not isinstance(entry,dict) or name.lower() in seen:
                raise ValueError("Invalid or duplicate NuGet package identity")
            canonical=name.lower()
            seen.add(canonical)
            path=framework+"/"+canonical
            version=entry.get("resolved")
            kind=entry.get("type")
            if kind not in ("Direct","Transitive","CentralTransitive") or not valid_semver(version) or "+" in version:
                unresolved.append(dict(path=path,reason="Project, unsupported package type or non-normalized version"))
                continue
            rows.append(dict(ecosystem="NuGet",name=canonical,version=version.lower(),path=path,framework=framework,kind=kind,source_verified=False))
            accepted[canonical]=entry
        for name,entry in sorted(accepted.items()):
            dependencies=entry.get("dependencies",{})
            if not isinstance(dependencies,dict):
                raise ValueError("Invalid NuGet dependency map")
            seen_dependencies=set()
            for target,declaration in dependencies.items():
                if len(edges)+len(missing)>=MAX_GRAPH_EDGES:
                    raise ValueError("NuGet graph exceeds edge limit")
                if not package_name(target) or not isinstance(declaration,str) or target.lower() in seen_dependencies:
                    raise ValueError("Invalid or duplicate NuGet dependency")
                target=target.lower()
                seen_dependencies.add(target)
                if target in accepted:
                    edges.append({"from":framework+"/"+name,"to":framework+"/"+target,"group":"locked-target"})
                else:
                    missing.append({"from":framework+"/"+name,"name":target,"reason":"Absent or excluded target package"})
    return dict(status="read",lockfile_version=doc["version"],packages=rows,unresolved=unresolved,edges=edges,unresolved_edges=missing,sha256=hashlib.sha256(source.encode()).hexdigest(),scope="Declared target-specific packages and same-target edges only; feed origin, version constraints, content hashes, project references and restore selection not verified")

def sbom(repository,sha,lock=None,python_lock=None,cargo_lock=None,nuget_lock=None):
    locks=[(key,v) for key,v in (("npm",lock),("pypi",python_lock),("cargo",cargo_lock),("nuget",nuget_lock)) if v is not None]
    def purl(p):
        return "pkg:"+{"npm":"npm","PyPI":"pypi","crates.io":"cargo","NuGet":"nuget"}[p["ecosystem"]]+"/"+quote(p["name"],safe="/")+"@"+quote(p["version"],safe="")
    components={}
    graph={}
    root="forge:root:"+sha
    for key,data in locks:
        by_path={p["path"]:purl(p) for p in data["packages"]}
        for p in data["packages"]:
            ref=purl(p)
            components[ref]={"type":"library","name":p["name"],"version":p["version"],"purl":ref,"bom-ref":ref}
            if key=="nuget":
                components[ref]["properties"]=[{"name":"forge:source","value":"declared-only; feed unverified"}]
        for edge in data.get("edges",[]):
            a=root if edge["from"]=="root" else by_path[edge["from"]]
            b=by_path[edge["to"]]
            graph.setdefault(a,set()).add(b)
    properties=[{"name":"forge:scope","value":"Supported pinned npm, Pipfile and Cargo registry entries; npm installed-path edges inferred, not semver-validated; Cargo public package edges resolved only from unique lockfile identities, workspace roots and feature/target activation not resolved; Python graph unavailable; NuGet declarations and same-target edges only, feed origin and restore selection unverified; unresolved entries excluded"}]
    for key,data in locks:
        properties.extend([{"name":"forge:"+key+":sha256","value":data["sha256"]},{"name":"forge:"+key+":unresolved","value":str(len(data["unresolved"])+len(data.get("unresolved_edges",[])))}])
    result={"bomFormat":"CycloneDX","specVersion":"1.6","version":1,"metadata":{"component":{"type":"application","name":repository,"version":sha,"bom-ref":root},"properties":properties},"components":[components[k] for k in sorted(components)]}
    if graph:
        result["dependencies"]=[{"ref":ref,"dependsOn":sorted(deps)} for ref,deps in sorted(graph.items())]
    return result
