"""Read-only public GitHub metadata discovery; never downloads executable code."""
import json
import os
import time
from urllib.error import HTTPError,URLError
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import quote

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class RateLimited(URLError):
    def __init__(self,retry_at):
        super().__init__("GitHub rate limit")
        self.retry_at=retry_at

def fetch(path):
    if not path.startswith("/repos/") or any(c in path for c in ("\r","\n","#")):
        raise ValueError("Only repository API paths allowed")
    headers={"Accept":"application/vnd.github+json","User-Agent":"TINDIOFORGE"}
    token=os.environ.get("FORGE_GITHUB_TOKEN")
    if token:
        headers["Authorization"]="Bearer "+token
    req=Request("https://api.github.com"+path,headers=headers)
    try:
        with build_opener(NoRedirect()).open(req,timeout=10) as response:
            data=response.read(1048577)
            if len(data)>1048576:
                raise ValueError("Metadata too large")
            return json.loads(data)
    except HTTPError as error:
        if error.code in (403,429) and (error.code==429 or error.headers.get("X-RateLimit-Remaining")=="0" or error.headers.get("Retry-After") or "rate limit" in str(error.reason).lower()):
            now=int(time.time())
            try:
                retry=max(now+int(error.headers.get("Retry-After","60")),int(error.headers.get("X-RateLimit-Reset","0")))
            except (TypeError,ValueError):
                retry=now+60
            raise RateLimited(retry) from error
        raise

def require_public(name,reader=fetch):
    meta=reader("/repos/"+name)
    if meta.get("private") is not False or str(meta.get("full_name","")).lower()!=name.lower():
        raise PermissionError("Public repository identity verification failed")
    return meta

def discover(service, token, name, category, reader=fetch):
    _,role=service.auth.identity(token)
    if role!="admin":
        raise PermissionError("Administrator required")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",name) or any(p in (".","..") for p in name.split("/")):
        raise ValueError("Invalid repository")
    path="/repos/"+name
    meta=reader(path)
    if meta.get("private") is True:
        raise PermissionError("Only public repositories are discoverable")
    if meta["full_name"].lower()!=name.lower():
        raise ValueError("Repository identity mismatch")
    commit=reader(path+"/commits/"+quote(meta["default_branch"],safe=""))
    sha=commit["sha"]
    license_id=(meta.get("license") or {}).get("spdx_id") or "UNKNOWN"
    previous=service.registry.db.execute("SELECT version.sha FROM version JOIN resource ON resource.id=version.resource_id WHERE name=?",(name.lower(),)).fetchall()
    rid=service.register(token,name,category,sha,license_id)
    manifest={"repository":name.lower(),"sha":sha,"default_branch":meta["default_branch"],"license_hint":license_id,"description":str(meta.get("description") or "")[:2000],"language":str(meta.get("language") or "")[:100],"archived":meta.get("archived") is True,"stars":meta.get("stargazers_count"),"updated_at":meta.get("updated_at")}
    db=service.registry.db
    db.execute("""CREATE TABLE IF NOT EXISTS discovery_manifest(
      resource_id INTEGER NOT NULL,sha TEXT NOT NULL,metadata TEXT NOT NULL,
      checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(resource_id,sha),
      FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
    with db:
        db.execute("INSERT INTO discovery_manifest(resource_id,sha,metadata) VALUES (?,?,?) ON CONFLICT(resource_id,sha) DO UPDATE SET metadata=excluded.metadata,checked_at=CURRENT_TIMESTAMP",(rid,sha,json.dumps(manifest)))
    return {"id":rid,"sha":sha,"license":license_id,"new_version":(sha,) not in previous,"status":service.governance.status(rid,sha),"metadata":manifest}
