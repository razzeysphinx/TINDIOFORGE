"""Read-only public GitHub metadata discovery; never downloads executable code."""
import json
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import quote

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def fetch(path):
    req=Request("https://api.github.com"+path,headers={"Accept":"application/vnd.github+json","User-Agent":"TINDIOFORGE"})
    with build_opener(NoRedirect()).open(req,timeout=10) as response:
        data=response.read(1048577)
        if len(data)>1048576:
            raise ValueError("Metadata too large")
        return json.loads(data)

def discover(service, token, name, category, reader=fetch):
    _,role=service.auth.identity(token)
    if role!="admin":
        raise PermissionError("Administrator required")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",name) or any(p in (".","..") for p in name.split("/")):
        raise ValueError("Invalid repository")
    path="/repos/"+name
    meta=reader(path)
    if meta["full_name"].lower()!=name.lower():
        raise ValueError("Repository identity mismatch")
    commit=reader(path+"/commits/"+quote(meta["default_branch"],safe=""))
    sha=commit["sha"]
    license_id=(meta.get("license") or {}).get("spdx_id") or "UNKNOWN"
    previous=service.registry.db.execute("SELECT version.sha FROM version JOIN resource ON resource.id=version.resource_id WHERE name=?",(name.lower(),)).fetchall()
    rid=service.register(token,name,category,sha,license_id)
    return {"id":rid,"sha":sha,"license":license_id,"new_version":(sha,) not in previous,"status":service.governance.status(rid,sha)}
