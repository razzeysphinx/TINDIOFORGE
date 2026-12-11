"""Pinned, reviewed static HTML fragments. No scripts, CSS, URLs or executable imports."""
import base64
import hashlib
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import quote
from forge_discover import fetch,require_public

LICENSES={"MIT","BSD-2-Clause","BSD-3-Clause","Apache-2.0","CC0-1.0"}
TAGS={"article","aside","section","div","span","p","h1","h2","h3","h4","h5","h6","ul","ol","li","strong","em","small","blockquote","code","pre","hr","br","button","nav","header","footer","figure","figcaption"}
VOID={"hr","br"}

class Fragment(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.stack=[]
    def handle_starttag(self,tag,attrs):
        if tag not in TAGS or len(self.stack)>=32:
            raise ValueError("Unsupported HTML element")
        # Reject executable and network-bearing attributes; discard styling classes.
        if any(key not in {"class","id","title","aria-label","role","type"} for key,_ in attrs):
            raise ValueError("Unsupported HTML attribute")
        self.parts.append("<"+tag+(' type="button"' if tag=="button" else "")+">")
        if tag not in VOID:
            self.stack.append(tag)
    def handle_endtag(self,tag):
        if not self.stack or self.stack.pop()!=tag:
            raise ValueError("Unbalanced HTML")
        self.parts.append("</"+tag+">")
    def handle_startendtag(self,tag,attrs):
        if tag not in VOID:
            raise ValueError("Unsupported self-closing tag")
        self.handle_starttag(tag,attrs)
    def handle_data(self,data):
        self.parts.append(escape(data))
    def handle_decl(self,decl):
        raise ValueError("Fragments only")
    def handle_pi(self,data):
        raise ValueError("Processing instructions forbidden")
    def unknown_decl(self,data):
        raise ValueError("Unsupported declaration")

def sanitize(source):
    if not isinstance(source,str) or not 1<=len(source)<=32768:
        raise ValueError("Invalid source length")
    # For a conventional standalone document, discard the head and render only
    # the body through exactly the same fail-closed fragment parser.
    match=re.fullmatch(r"\s*<!doctype html>\s*<html(?:\s+[^<>]*)?>\s*<head>.*?</head>\s*<body(?:\s+[^<>]*)?>(.*?)</body>\s*</html>\s*",source,re.I|re.S)
    parser=Fragment()
    parser.feed(match.group(1) if match else source)
    parser.close()
    if parser.stack or not parser.parts:
        raise ValueError("Incomplete fragment")
    return "".join(parser.parts)

def decode_file(data,limit):
    if data.get("type")!="file" or data.get("encoding")!="base64":
        raise ValueError("Regular file required")
    raw=base64.b64decode("".join(data["content"].split()),validate=True)
    if not 0<len(raw)<=limit:
        raise ValueError("File size limit")
    # Verify the Git blob hash returned with the bytes.
    expected=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if data.get("sha")!=expected:
        raise ValueError("Blob integrity mismatch")
    return raw.decode("utf-8")

class Upstream:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS upstream_fragment(
          id INTEGER PRIMARY KEY,resource_id INTEGER NOT NULL,sha TEXT NOT NULL,path TEXT NOT NULL,
          source TEXT NOT NULL,rendered TEXT NOT NULL,digest TEXT NOT NULL,license_text TEXT NOT NULL,
          reviewer TEXT NOT NULL,evidence TEXT NOT NULL, UNIQUE(resource_id,sha,path),
          FOREIGN KEY(resource_id,sha) REFERENCES version(resource_id,sha))""")
    def approved(self,resource_id,sha):
        if self.service.governance.status(resource_id,sha)!="approved":
            raise PermissionError("Approved resource version required")
    def import_fragment(self,token,resource_id,sha,path,evidence,reader=fetch):
        reviewer,role=self.service.auth.identity(token)
        if role!="admin":
            raise PermissionError("Administrator required")
        self.approved(resource_id,sha)
        if not re.fullmatch(r"[A-Za-z0-9_. /-]{1,250}\.html?",path) or any(part in ("",".","..") for part in path.split("/")):
            raise ValueError("Relative HTML file path required")
        if not isinstance(evidence,str) or not 1<=len(evidence.strip())<=2000:
            raise ValueError("File-specific licensing review required")
        row=self.db.execute("SELECT name,license FROM resource JOIN version ON resource.id=version.resource_id WHERE resource.id=? AND sha=?",(resource_id,sha)).fetchone()
        if not row or row[1] not in LICENSES:
            raise PermissionError("Unsupported license")
        name,license_id=row
        if any(p in (".","..") for p in name.split("/")):
            raise ValueError("Invalid repository")
        if reader is fetch:
            require_public(name)
        prefix="/repos/"+name
        license_data=reader(prefix+"/license?ref="+sha)
        if (license_data.get("license") or {}).get("spdx_id")!=license_id:
            raise PermissionError("Pinned license mismatch")
        license_text=decode_file(license_data,65536)
        data=reader(prefix+"/contents/"+quote(path,safe="/")+"?ref="+sha)
        if data.get("path")!=path:
            raise ValueError("Source path mismatch")
        source=decode_file(data,32768)
        rendered=sanitize(source)
        digest=hashlib.sha256(source.encode()).hexdigest()
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO upstream_fragment(resource_id,sha,path,source,rendered,digest,license_text,reviewer,evidence) VALUES (?,?,?,?,?,?,?,?,?)",(resource_id,sha,path,source,rendered,digest,license_text,reviewer,evidence))
            id_,stored=self.db.execute("SELECT id,digest FROM upstream_fragment WHERE resource_id=? AND sha=? AND path=?",(resource_id,sha,path)).fetchone()
            if stored!=digest:
                raise ValueError("Conflicting immutable source")
        return {"id":id_,"digest":digest}
    def list(self,token):
        self.service.auth.identity(token)
        return [dict(id=i,resource_id=r,sha=s,path=p,digest=d,license_id=l,exportable=l in {"MIT","CC0-1.0"}) for i,r,s,p,d,l in self.db.execute("SELECT f.id,f.resource_id,f.sha,f.path,f.digest,v.license FROM upstream_fragment f JOIN version v ON f.resource_id=v.resource_id AND f.sha=v.sha ORDER BY f.id") if self.service.governance.status(r,s)=="approved"]
    def get(self,token,fragment_id):
        self.service.auth.identity(token)
        row=self.db.execute("SELECT f.resource_id,f.sha,f.path,f.rendered,f.digest,f.license_text,r.name,v.license FROM upstream_fragment f JOIN resource r ON r.id=f.resource_id JOIN version v ON v.resource_id=f.resource_id AND v.sha=f.sha WHERE f.id=?",(fragment_id,)).fetchone()
        if not row:
            raise LookupError("Unknown fragment")
        rid,sha,path,rendered,digest,license_text,name,license_id=row
        self.approved(rid,sha)
        return dict(resource=name,sha=sha,path=path,rendered=rendered,digest=digest,license_text=license_text,license_id=license_id)
    def preview(self,token,fragment_id):
        data=self.get(token,fragment_id)
        return {"html":'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><style>body{font:16px system-ui;padding:20px}pre{white-space:pre-wrap}</style><main><p>Sanitized upstream HTML; styling and scripts excluded.</p><p>'+escape(data["resource"]+" / "+data["path"]+" @ "+data["sha"])+'</p>'+data["rendered"]+'<details><summary>Source license</summary><pre>'+escape(data["license_text"])+'</pre></details></main></html>'}
