"""Loopback-only development API. Not a production server."""
import argparse
from forge_discover import discover
from urllib.error import URLError
import base64
from forge_generate import export, generate
import getpass
import json
import sqlite3
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
from forge_registry import Registry
from forge_service import ForgeService
from forge_projects import Projects
from forge_collections import Collections

def handler(service):
    collections=Collections(service)
    projects=Projects(service)
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data):
            body=json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(body)
        def token(self):
            value=self.headers.get("Authorization","")
            if not value.startswith("Bearer "):
                raise PermissionError("Authentication required")
            return value[7:]
        def dispatch(self):
            path=urlsplit(self.path)
            if self.command=="GET":
                if path.path=="/health":
                    return {"status":"ok"}
                if path.path=="/projects":
                    return projects.list(self.token())
                if path.path=="/collections":
                    return collections.list(self.token())
                if path.path=="/catalog":
                    return service.catalog(self.token(),parse_qs(path.query).get("q",[""])[0])
                if path.path=="/identity":
                    username,role=service.auth.identity(self.token())
                    return {"username":username,"role":role}
                if path.path=="/resources":
                    return service.search(self.token(),parse_qs(path.query).get("q",[""])[0])
                raise LookupError()
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=16384:
                raise ValueError("Invalid body size")
            if self.headers.get_content_type()!="application/json":
                raise ValueError("JSON required")
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError("Object required")
            if path.path=="/login":
                return {"token":service.auth.login(**data)}
            if path.path=="/logout":
                service.auth.logout(self.token())
                return {"ok":True}
            if path.path=="/resources":
                return {"id":service.register(self.token(),**data)}
            if path.path=="/discover":
                return discover(service,self.token(),data["name"],data["category"])
            if path.path=="/projects/save":
                return projects.save(self.token(),**data)
            if path.path=="/generate":
                service.auth.identity(self.token())
                return {"zip":base64.b64encode(export(**data)).decode("ascii")}
            if path.path=="/preview":
                service.auth.identity(self.token())
                return {"html":generate(**data)["index.html"].replace('<link rel="stylesheet" href="style.css">',"<style>"+generate(**data)["style.css"]+"</style>")}
            if path.path=="/collections/add":
                collections.add(self.token(),**data)
                return {"ok":True}
            if path.path=="/collections/remove":
                collections.remove(self.token(),**data)
                return {"ok":True}
            if path.path=="/review":
                service.review(self.token(),**data)
                return {"ok":True}
            raise LookupError()
        def run_request(self):
            if self.command == 'GET' and self.path in ('/', '/dashboard.js'):
                name = 'dashboard.html' if self.path == '/' else 'dashboard.js'
                body = Path(__file__).with_name(name).read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8' if name.endswith('.html') else 'text/javascript; charset=utf-8')
                self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; frame-src 'self' about:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            try:
                self.reply(200,self.dispatch())
            except PermissionError:
                self.reply(403,{"error":"Access denied"})
            except URLError:
                self.reply(502,{"error":"GitHub metadata unavailable"})
            except LookupError:
                self.reply(404,{"error":"Not found"})
            except (ValueError,TypeError,AttributeError,KeyError,sqlite3.IntegrityError):
                self.reply(400,{"error":"Invalid request"})
        do_GET=run_request
        do_POST=run_request
    return Handler

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default="forge.db")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--create-admin")
    args=parser.parse_args()
    registry=Registry(args.db)
    try:
        service=ForgeService(registry)
        if args.create_admin:
            service.auth.create_account(args.create_admin,getpass.getpass("Password: "),"admin")
        else:
            with HTTPServer(("127.0.0.1",args.port),handler(service)) as server:
                server.serve_forever()
    finally:
        registry.close()

if __name__=="__main__":
    main()
