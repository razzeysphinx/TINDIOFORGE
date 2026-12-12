"""Loopback-only development API. Not a production server."""
import argparse
from forge_discover import discover,RateLimited
from urllib.error import URLError
import base64
from forge_assembly import assemble, export_assembled
from forge_framework import export_framework
import getpass
import json
import sqlite3
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
from forge_registry import Registry
from forge_service import ForgeService
from forge_projects import Projects
from forge_resource_preview import preview as resource_preview
from forge_collections import Collections
from forge_upstream import Upstream
from forge_blueprints import recommend
from forge_intelligence import plan as plan_brief
from forge_compatibility import check as compatibility
from forge_jobs import DiscoveryJobs
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
from forge_design import Designs
from forge_canvas import BlockStyles
from forge_versions import Versions
from forge_quality import audit
from forge_scheduler import Scheduler
from forge_industries import profiles
from forge_templates import catalog as templates
from forge_motion import catalog as motion_catalog,preview as motion_preview
from forge_components import catalog as component_catalog,preview as component_preview,section_preview,ComponentPresets,SectionPresets
from forge_seed import seed
from forge_starters import catalog as starter_catalog
from forge_audit_catalog import catalog as audit_catalog,register as register_audited
from forge_pages import preview_navigation,normalize as normalize_pages,normalize_navigation
from forge_site_motion import TAG as CANVAS_SCRIPT_TAG,normalize as normalize_site_motion
from forge_media import Media
from forge_application import ScenarioSuites
from forge_application_presets import ApplicationPresets
from forge_business_presets import BusinessPresets
import time

def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def handler(service):
    collections=Collections(service)
    projects=Projects(service)
    upstream=Upstream(service)
    jobs=DiscoveryJobs(service)
    inventory=Inventory(service)
    vulnerabilities=Vulnerabilities(service)
    designs=Designs(service)
    block_styles=BlockStyles(service)
    component_presets=ComponentPresets(service)
    section_presets=SectionPresets(service)
    versions=Versions(service)
    media=Media(service)
    scenario_suites=ScenarioSuites(service)
    application_presets=ApplicationPresets(service)
    business_presets=BusinessPresets(service)
    scheduler=Scheduler(service)
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data):
            body=json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(body)
        def token(self):
            value=self.headers.get("Authorization","")
            if len(self.headers.get_all("Authorization",[]))!=1 or not value.startswith("Bearer ") or not 1<=len(value[7:])<=128:
                raise PermissionError("Authentication required")
            return value[7:]
        def dispatch(self):
            path=urlsplit(self.path)
            if self.command=="GET":
                if path.path=="/health":
                    return {"status":"ok"}
                if path.path=="/media":
                    return media.list(self.token())
                if path.path=="/business/presets":
                    return business_presets.list(self.token())
                if path.path=="/application/presets":
                    return application_presets.list(self.token())
                if path.path=="/application/suites":
                    return scenario_suites.list(self.token())
                if path.path=="/styles/presets":
                    return block_styles.list(self.token())
                if path.path=="/sections/presets":
                    return section_presets.list(self.token())
                if path.path=="/components/presets":
                    return component_presets.list(self.token())
                if path.path=="/components":
                    service.auth.identity(self.token())
                    return component_catalog()
                if path.path=="/motion":
                    service.auth.identity(self.token())
                    return motion_catalog()
                if path.path=="/starters":
                    service.auth.identity(self.token())
                    return starter_catalog()
                if path.path=="/audit-catalog":
                    service.auth.identity(self.token())
                    return audit_catalog()
                if path.path=="/profiles":
                    service.auth.identity(self.token())
                    return profiles()
                if path.path=="/templates":
                    service.auth.identity(self.token())
                    return templates()
                if path.path=="/designs":
                    return designs.list(self.token())
                if path.path=="/schedules":
                    return scheduler.list(self.token())
                if path.path=="/jobs":
                    return jobs.list(self.token())
                if path.path=="/upstream":
                    return upstream.list(self.token())
                if path.path=="/projects/archived":
                    return projects.list(self.token(),archived=True)
                if path.path=="/projects":
                    return projects.list(self.token())
                if path.path=="/collections":
                    return collections.list(self.token())
                if path.path=="/catalog":
                    return service.catalog(self.token(),parse_qs(path.query).get("q",[""])[0])
                if path.path=="/account/sessions":
                    return service.auth.session_summary(self.token())
                if path.path=="/identity":
                    username,role=service.auth.identity(self.token())
                    return {"username":username,"role":role}
                if path.path=="/resources":
                    return service.search(self.token(),parse_qs(path.query).get("q",[""])[0])
                raise LookupError()
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length",[]))!=1:
                raise ValueError("Ambiguous body framing")
            size=int(self.headers.get("Content-Length","0"))
            # Authoring bodies can include multiple pages of validated text.
            # Keep public and unrelated routes at the small default limit.
            if path.path in {"/projects/save","/preview","/generate","/quality","/source/list","/source/read","/framework/export"}:
                limit=4*1024*1024
            elif path.path in {"/pages/validate","/sections/preview","/sections/presets/save","/compatibility","/application/boundaries","/application/scenarios","/application/suites/save","/application/presets/save","/application/presets/read","/business/presets/save","/business/presets/read","/business/validate"}:
                limit=512*1024
            elif path.path in {"/components/preview","/components/presets/save"}:
                limit=64*1024
            elif path.path=="/media/upload":
                limit=650000
            else:
                limit=16384
            if limit>16384:
                service.auth.identity(self.token())
            if not 0<size<=limit:
                raise ValueError("Invalid body size")
            if self.headers.get_content_type()!="application/json":
                raise ValueError("JSON required")
            raw=self.rfile.read(size)
            if len(raw)!=size:
                raise ValueError("Incomplete body")
            data=json.loads(raw,object_pairs_hook=unique_object)
            if not isinstance(data,dict):
                raise ValueError("Object required")
            if path.path=="/login":
                service.auth.throttle()
                return {"token":service.auth.login(**data)}
            if path.path=="/account/revoke-others":
                if data:
                    raise ValueError("Unexpected fields")
                return service.auth.revoke_other_sessions(self.token())
            if path.path=="/account/password":
                if set(data)!={"current_password","new_password"}:
                    raise ValueError("Invalid password change")
                return service.auth.change_password(self.token(),**data)
            if path.path=="/logout":
                service.auth.logout(self.token())
                return {"ok":True}
            if path.path=="/resources":
                return {"id":service.register(self.token(),**data)}
            if path.path=="/audit-catalog/register":
                return register_audited(service,self.token(),data["id"])
            if path.path=="/seed/references":
                return seed(service,self.token())
            if path.path=="/discover":
                return discover(service,self.token(),data["name"],data["category"])
            if path.path=="/versions/activate":
                return versions.activate(self.token(),data["resource_id"],data["sha"])
            if path.path=="/versions/manifest":
                return versions.manifest(self.token(),data["resource_id"],data["sha"])
            if path.path=="/source/list":
                files=assemble(service,self.token(),data)
                return [{"path":name,"bytes":len(content.encode("utf-8"))} for name,content in sorted(files.items())]
            if path.path=="/source/read":
                files=assemble(service,self.token(),data["brief"])
                name=data["path"]
                if not isinstance(name,str) or name not in files:
                    raise LookupError("Unknown generated file")
                raw=files[name]
                if len(raw.encode("utf-8"))>1048576:
                    raise ValueError("Generated source exceeds inspection limit; export ZIP instead")
                return {"path":name,"content":raw}
            if path.path=="/quality":
                return audit(assemble(service,self.token(),data))
            if path.path=="/designs/save":
                return designs.save(self.token(),**data)
            if path.path=="/schedules/set":
                return scheduler.set(self.token(),**data)
            if path.path=="/jobs/create":
                return jobs.create(self.token(),data["resource_ids"])
            if path.path=="/jobs/step":
                return jobs.step(self.token(),data["job_id"])
            if path.path=="/jobs/cancel":
                return jobs.cancel(self.token(),data["job_id"])
            if path.path=="/inventory/scan":
                return inventory.scan(self.token(),data["resource_id"],data["sha"])
            if path.path=="/vulnerabilities/scan":
                return vulnerabilities.scan(self.token(),data["resource_id"],data["sha"])
            if path.path=="/vulnerabilities/start":
                return vulnerabilities.start(self.token(),data["resource_id"],data["sha"])
            if path.path=="/vulnerabilities/step":
                return vulnerabilities.step(self.token(),data["id"])
            if path.path=="/vulnerabilities/status":
                return vulnerabilities.status(self.token(),data["id"])
            if path.path=="/vulnerabilities/cancel":
                return vulnerabilities.cancel(self.token(),data["id"])
            if path.path=="/vulnerabilities/get":
                return vulnerabilities.get(self.token(),data["resource_id"],data["sha"])
            if path.path=="/inventory/lockfile":
                return inventory.lockfile(self.token(),data["resource_id"],data["sha"],kind=data.get("kind","npm"))
            if path.path=="/inventory/gomod":
                return inventory.go_manifest(self.token(),data["resource_id"],data["sha"])
            if path.path=="/inventory/sbom":
                return inventory.sbom(self.token(),data["resource_id"],data["sha"])
            if path.path=="/inventory/compare":
                return inventory.compare(self.token(),**data)
            if path.path=="/inventory/get":
                return inventory.get(self.token(),data["resource_id"],data["sha"])
            if path.path=="/media/upload":
                return media.upload(self.token(),**data)
            if path.path=="/media/remove":
                return media.remove(self.token(),data["id"])
            if path.path=="/styles/presets/save":
                return block_styles.save(self.token(),**data)
            if path.path=="/styles/presets/remove":
                return block_styles.remove(self.token(),**data)
            if path.path=="/sections/preview":
                service.auth.identity(self.token())
                if "section" in data:
                    if set(data)!={"section","theme"}:
                        raise ValueError("Invalid section preview request")
                    return section_preview(data["section"],data["theme"])
                return section_preview(data)
            if path.path=="/sections/presets/save":
                return section_presets.save(self.token(),**data)
            if path.path=="/sections/presets/remove":
                return section_presets.remove(self.token(),**data)
            if path.path=="/components/presets/save":
                return component_presets.save(self.token(),**data)
            if path.path=="/components/presets/remove":
                return component_presets.remove(self.token(),**data)
            if path.path=="/components/preview":
                service.auth.identity(self.token())
                return component_preview(data)
            if path.path=="/motion/validate-model":
                service.auth.identity(self.token())
                if data.get("mode") not in {"obj-mesh-viewer","gltf-mesh-viewer"}:
                    raise ValueError("Restricted model required")
                normalize_site_motion(data)
                return {"ok":True}
            if path.path=="/motion/preview":
                service.auth.identity(self.token())
                return motion_preview(data)
            if path.path=="/compatibility":
                return compatibility(service,self.token(),data["fragment_ids"],data["component_blocks"],data["layout"])
            if path.path=="/intelligence/plan":
                return plan_brief(service,self.token(),data["text"])
            if path.path=="/recommend":
                return recommend(service,self.token(),data["industry"])
            if path.path=="/upstream/import":
                return upstream.import_fragment(self.token(),data["resource_id"],data["sha"],data["path"],data["evidence"])
            if path.path=="/upstream/preview":
                return upstream.preview(self.token(),data["fragment_id"])
            if path.path=="/resource-preview":
                return resource_preview(service,self.token(),**data)
            if path.path=="/application/validate":
                service.auth.identity(self.token())
                from forge_application import normalize as normalize_application
                return normalize_application(data['application'],data['items'])
            if path.path=="/business/validate":
                service.auth.identity(self.token())
                from forge_business_presets import validate
                if set(data)!={"industry","items","business_settings","commerce"}:
                    raise ValueError("Invalid business validation request")
                return validate(data["industry"],data["items"],data["business_settings"],data["commerce"])
            if path.path=="/business/presets/read":
                return business_presets.read(self.token(),**data)
            if path.path=="/business/presets/save":
                return business_presets.save(self.token(),**data)
            if path.path=="/business/presets/remove":
                return business_presets.remove(self.token(),**data)
            if path.path=="/application/presets/read":
                return application_presets.read(self.token(),**data)
            if path.path=="/application/presets/save":
                return application_presets.save(self.token(),**data)
            if path.path=="/application/presets/remove":
                return application_presets.remove(self.token(),**data)
            if path.path=="/application/suites/read":
                return scenario_suites.read(self.token(),**data)
            if path.path=="/application/suites/save":
                return scenario_suites.save(self.token(),**data)
            if path.path=="/application/suites/remove":
                return scenario_suites.remove(self.token(),**data)
            if path.path=="/application/scenarios":
                service.auth.identity(self.token())
                from forge_application import normalize,scenario_report
                if set(data)!={"application","items","cases"}:
                    raise ValueError("Invalid scenario request")
                return scenario_report(normalize(data["application"],data["items"]),data["cases"])
            if path.path=="/application/boundaries":
                service.auth.identity(self.token())
                from forge_application import normalize,boundary_report
                if set(data)!={"application","items"}:
                    raise ValueError("Invalid boundary report request")
                return boundary_report(normalize(data["application"],data["items"]))
            if path.path=="/application/test":
                service.auth.identity(self.token())
                from forge_application import normalize,calculate
                if set(data)!={"application","items","values"}:
                    raise ValueError("Invalid application test")
                return calculate(normalize(data["application"],data["items"]),data["values"])
            if path.path=="/pages/navigation/validate":
                service.auth.identity(self.token())
                return normalize_navigation(data["pages"])
            if path.path=="/pages/validate":
                service.auth.identity(self.token())
                return normalize_pages([data["page"]])[0]
            if path.path=="/projects/history/page":
                return projects.history_page(self.token(),**data)
            if path.path=="/projects/history/application-tests":
                return projects.test_saved_application(self.token(),**data)
            if path.path=="/projects/history/compare":
                return projects.compare(self.token(),**data)
            if path.path=="/projects/history":
                return projects.history(self.token(),**data)
            if path.path=="/projects/restore":
                return projects.restore(self.token(),**data)
            if path.path=="/projects/archive":
                return projects.set_archived(self.token(),**data)
            if path.path=="/projects/duplicate":
                return projects.duplicate(self.token(),**data)
            if path.path=="/projects/save":
                return projects.save(self.token(),**data)
            if path.path=="/framework/export":
                return {"zip":base64.b64encode(export_framework(service,self.token(),data["brief"],data["target"])).decode("ascii")}
            if path.path=="/generate":
                service.auth.identity(self.token())
                return {"zip":base64.b64encode(export_assembled(service,self.token(),data)).decode("ascii")}
            if path.path=="/preview":
                service.auth.identity(self.token())
                selected=data.pop("preview_page","index.html")
                page=assemble(service,self.token(),data)
                if not isinstance(selected,str) or not selected.endswith(".html") or selected not in page:
                    raise ValueError("Unknown project preview page")
                return {"html":preview_navigation(page[selected]).replace(CANVAS_SCRIPT_TAG,"").replace('<link rel="stylesheet" href="style.css">',"<style>"+page["style.css"]+"</style>")}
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
            self.connection.settimeout(15)
            hosts={"127.0.0.1:"+str(self.server.server_port),"localhost:"+str(self.server.server_port)}
            host=self.headers.get("Host","")
            if host not in hosts or len(self.headers.get_all("Host",[]))!=1:
                return self.reply(403,{"error":"Invalid host"})
            if self.headers.get_all("Origin",[]) not in ([],["http://"+host]):
                return self.reply(403,{"error":"Invalid origin"})
            if self.command == 'GET' and self.path in ('/', '/dashboard.js', '/motion-lab', '/motion-lab.js'):
                name = {'/':'dashboard.html','/dashboard.js':'dashboard.js','/motion-lab':'motion_lab.html','/motion-lab.js':'motion_lab.js'}[self.path]
                body = Path(__file__).with_name(name).read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8' if name.endswith('.html') else 'text/javascript; charset=utf-8')
                policy="default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; frame-src 'self' about:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
                if name=='motion_lab.html':
                    policy+="; img-src data: blob:"
                elif name=='dashboard.html':
                    policy+="; img-src data:"
                self.send_header('Content-Security-Policy',policy)
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Cache-Control','no-store')
                self.send_header('Referrer-Policy','no-referrer')
                self.send_header('Cross-Origin-Resource-Policy','same-origin')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            try:
                self.reply(200,self.dispatch())
            except BlockingIOError:
                self.reply(429,{"error":"Too many login attempts"})
            except PermissionError:
                self.reply(403,{"error":"Access denied"})
            except RateLimited as error:
                self.reply(429,{"error":"GitHub rate limit","retry_at":error.retry_at})
            except URLError:
                self.reply(502,{"error":"External metadata or advisory service unavailable"})
            except LookupError:
                self.reply(404,{"error":"Not found"})
            except (ValueError,TypeError,AttributeError,KeyError,sqlite3.IntegrityError,TimeoutError):
                self.reply(400,{"error":"Invalid request"})
        do_GET=run_request
        do_POST=run_request
    return Handler

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default="forge.db")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--create-admin")
    parser.add_argument("--scheduler-admin",help="Opt-in local scheduling while server runs; requires an existing admin password")
    args=parser.parse_args()
    registry=Registry(args.db)
    try:
        service=ForgeService(registry)
        if args.create_admin:
            service.auth.create_account(args.create_admin,getpass.getpass("Password: "),"admin")
        else:
            if args.scheduler_admin:
                token=service.auth.login(args.scheduler_admin,getpass.getpass("Scheduler admin password: "))
                scheduler=Scheduler(service)
                try:
                    scheduler.jobs.admin(token)
                    with HTTPServer(("127.0.0.1",args.port),handler(service)) as server:
                        server.timeout=1
                        next_tick=0
                        while True:
                            server.handle_request()
                            if time.monotonic()>=next_tick:
                                # Explicit local scheduler opt-in authorizes renewing only its private process token.
                                try:
                                    service.auth.renew_scheduler_session(token)
                                    scheduler.tick(token)
                                except PermissionError:
                                    print("Scheduler authorization expired or was revoked; restart to resume.",flush=True)
                                    server.serve_forever()
                                    break
                                next_tick=time.monotonic()+60
                finally:
                    service.auth.logout(token)
            else:
                with HTTPServer(("127.0.0.1",args.port),handler(service)) as server:
                    server.serve_forever()
    finally:
        registry.close()

if __name__=="__main__":
    main()
