"""Standalone local business request inbox; no payments or automatic confirmations."""
import argparse
import datetime as dt
import json
import sqlite3
from contextlib import closing
import re
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from forge_industries import validate_details
import forge_commerce as commerce
import forge_application as application_module
from forge_customer import Portal
from forge_business import normalize,initialize_stock,check_acceptance,release_stock,check_schedule

ROOT=Path(__file__).resolve().parent
portal=Portal(ROOT/"requests.db")

def schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, name TEXT NOT NULL, item TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    columns={r[1] for r in conn.execute("PRAGMA table_info(requests)")}
    for column,definition in (("industry","TEXT NOT NULL DEFAULT 'legacy'"),("details","TEXT NOT NULL DEFAULT '{}'"),("status","TEXT NOT NULL DEFAULT 'pending'"),("allocation","TEXT NOT NULL DEFAULT '{}'")):
        if column not in columns:
            conn.execute("ALTER TABLE requests ADD COLUMN "+column+" "+definition)
    conn.execute("CREATE INDEX IF NOT EXISTS requests_status_id ON requests(status,id DESC)")

def save_request(db,name,item,industry="legacy",details=None):
    if not isinstance(name,str) or not isinstance(item,str) or not 1<=len(name.strip())<=100 or not 1<=len(item.strip())<=200:
        raise ValueError("Invalid request")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        return conn.execute("INSERT INTO requests(name,item,industry,details) VALUES (?,?,?,?)",(name.strip(),item,industry,json.dumps(details or {},ensure_ascii=False))).lastrowid

def details_for(industry,data,settings=None,item=None):
    fields=dict(data)
    provider=fields.pop("provider",None)
    details=validate_details(industry,fields)
    if provider is not None:
        details["provider"]=provider
    check_schedule(item,details,settings or {})
    return details

def list_requests(db):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        return [dict(id=i,name=n,item=item,industry=industry,details=json.loads(details),status=status,created_at=created) for i,n,item,industry,details,status,created in conn.execute("SELECT id,name,item,industry,details,status,created_at FROM requests ORDER BY id")]

def request_page(db,status="all",limit=50,offset=0):
    """Bounded page with consistent status counts; original CLI list remains available."""
    if status not in ("all","pending","accepted","declined","cancelled","fulfilled") or type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=5000000:
        raise ValueError("Invalid request page")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        counts=dict(conn.execute("SELECT status,count(*) FROM requests GROUP BY status"))
        query="SELECT id,name,item,industry,details,status,created_at FROM requests"
        params=()
        if status!="all":
            query+=" WHERE status=?"
            params=(status,)
        query+=" ORDER BY id DESC LIMIT ? OFFSET ?"
        rows=[dict(id=i,name=n,item=item,industry=industry,details=json.loads(details),status=s,created_at=created) for i,n,item,industry,details,s,created in conn.execute(query,(*params,limit,offset))]
        return {"rows":rows,"counts":counts,"total":sum(counts.values()) if status=="all" else counts.get(status,0)}

def request_day(db,day,status="all",limit=50,offset=0,provider=None):
    """Operator schedule: actual allocation snapshots, not recalculated durations."""
    if not isinstance(day,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",day):
        raise ValueError("Invalid schedule date")
    date=dt.date.fromisoformat(day)
    if not 1900<=date.year<=9998 or status not in {"all","pending","accepted","fulfilled"} or type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=5000000:
        raise ValueError("Invalid schedule filter")
    if provider is not None and (not isinstance(provider,str) or len(provider)>100):
        raise ValueError("Invalid provider filter")
    start=day+"T00:00:00"
    end=(date+dt.timedelta(days=1)).isoformat()+"T00:00:00"
    # Legacy rows without an allocation retain their requested date/time and
    # are explicitly marked as unknown-duration rather than guessing.
    sql="""WITH raw AS (
        SELECT id,item,status,CASE WHEN json_valid(details) THEN details ELSE '{}' END AS d,
          CASE WHEN json_valid(allocation) THEN allocation ELSE '{}' END AS a
        FROM requests WHERE status IN ('pending','accepted','fulfilled')
    ), slots AS (
        SELECT id,item,status,json_extract(d,'$.date') AS day,
          json_extract(d,'$.time') AS requested_time,
          coalesce(json_extract(a,'$.provider'),json_extract(d,'$.provider')) AS provider,
          json_extract(a,'$.start') AS allocated_start,
          json_extract(a,'$.end') AS allocated_end
        FROM raw
    ), matching AS (
        SELECT *,CASE WHEN status!='pending' AND
          typeof(allocated_start)='text' AND typeof(allocated_end)='text'
          AND allocated_start<allocated_end THEN 1 ELSE 0 END AS recorded
        FROM slots
    )
    """
    where=""" WHERE ((recorded=1 AND allocated_start<? AND allocated_end>?)
        OR (recorded=0 AND day=? AND typeof(requested_time)='text'))
        AND (?='all' OR status=?)"""
    params=(end,start,day,status,status)
    if provider is not None:
        where+=" AND coalesce(provider,'')=?"
        params=(*params,provider)
    with closing(sqlite3.connect(db)) as conn,conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        total=conn.execute(sql+"SELECT count(*) FROM matching"+where,params).fetchone()[0]
        rows=conn.execute(sql+"""SELECT id,item,status,provider,
            CASE WHEN recorded=1 THEN allocated_start ELSE day||'T'||requested_time END,
            CASE WHEN recorded=1 THEN allocated_end ELSE NULL END,recorded
            FROM matching"""+where+" ORDER BY 5,id LIMIT ? OFFSET ?",(*params,limit,offset))
        return {"day":day,"status":status,"total":total,"rows":[dict(id=i,item=item,status=s,provider=p,start=a,end=b,recorded=bool(r)) for i,item,s,p,a,b,r in rows]}

def set_status(db,id_,status,settings=None):
    if status not in {"accepted","declined","cancelled","fulfilled"}:
        raise ValueError("Invalid status")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        row=conn.execute("SELECT item,industry,details,status,allocation FROM requests WHERE id=?",(id_,)).fetchone()
        if not row:
            raise ValueError("Request not found")
        item,industry,details,previous,raw=row
        transitions={"pending":{"accepted","declined","cancelled"},"accepted":{"cancelled","fulfilled"}}
        if status not in transitions.get(previous,set()):
            raise ValueError("Invalid request status transition")
        allocation=json.loads(raw)
        if status=="accepted":
            allocation=check_acceptance(conn,item,industry,json.loads(details),settings or {})
        if status=="cancelled" and previous=="accepted":
            if "stock" not in allocation and industry=="retail":
                raise ValueError("Legacy accepted retail request lacks allocation; reconcile stock manually before migration")
            release_stock(conn,item,allocation)
        conn.execute("UPDATE requests SET status=?,allocation=? WHERE id=?",(status,json.dumps(allocation),id_))
        conn.execute("CREATE TABLE IF NOT EXISTS request_event(id INTEGER PRIMARY KEY,request_id INTEGER NOT NULL,previous TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("INSERT INTO request_event(request_id,previous,status) VALUES (?,?,?)",(id_,previous,status))

def reschedule(db,id_,date,time,settings,provider=None):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        row=conn.execute("SELECT item,industry,details,status,allocation FROM requests WHERE id=?",(id_,)).fetchone()
        if not row or row[3] not in {"pending","accepted"}:
            raise ValueError("Active booking required")
        item,industry,raw,status,allocation=row
        old=json.loads(raw)
        if "date" not in old:
            raise ValueError("Booking required")
        fields={k:str(v) for k,v in old.items()}
        fields.update(date=date,time=time)
        if provider is not None:
            fields["provider"]=provider
        new=details_for(industry,fields,settings,item)
        if new==old:
            raise ValueError("Booking unchanged")
        if status=="accepted":
            allocation=json.dumps(check_acceptance(conn,item,industry,new,settings,exclude_id=id_))
        conn.execute("UPDATE requests SET details=?,allocation=? WHERE id=?",(json.dumps(new),allocation,id_))
        conn.execute("CREATE TABLE IF NOT EXISTS booking_change(id INTEGER PRIMARY KEY,request_id INTEGER NOT NULL,previous TEXT NOT NULL,current TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("INSERT INTO booking_change(request_id,previous,current) VALUES (?,?,?)",(id_,raw,json.dumps(new)))
        return new

def booking_history(db,id_):
    with closing(sqlite3.connect(db)) as conn, conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='booking_change'").fetchone():
            return []
        return [dict(previous=json.loads(a),current=json.loads(b),created_at=c) for a,b,c in conn.execute("SELECT previous,current,created_at FROM booking_change WHERE request_id=? ORDER BY id",(id_,))]

def project_settings():
    brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
    return normalize(brief["industry"],brief["items"],brief.get("business_settings"))

def inventory(db,settings,item=None,quantity=None):
    if not settings.get("stock"):
        raise ValueError("Stock control not configured for this project")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        initialize_stock(conn,settings)
        if item is not None:
            if item not in settings["stock"] or type(quantity) is not int or not 0<=quantity<=1000000:
                raise ValueError("Invalid stock adjustment")
            conn.execute("UPDATE inventory SET quantity=? WHERE item=?",(quantity,item))
        return dict(conn.execute("SELECT item,quantity FROM inventory ORDER BY item"))

def history(db,id_):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='request_event'").fetchone():
            return []
        return [dict(previous=p,status=s,created_at=t) for p,s,t in conn.execute("SELECT previous,status,created_at FROM request_event WHERE request_id=? ORDER BY id",(id_,))]

def calendar(db):
    return [r for r in list_requests(db) if r["status"]=="accepted" and "date" in r["details"]]

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)
    def valid_host(self):
        return len(self.headers.get_all("Host",[]))==1 and self.headers.get("Host","") in ("127.0.0.1:"+str(self.server.server_port),"localhost:"+str(self.server.server_port))
    def do_GET(self):
        if not self.valid_host():
            return self.reply(403,b"Forbidden")
        account_page=re.fullmatch(r"/account(?:\?page=([1-9][0-9]{0,5}))?",self.path)
        if account_page or self.path=="/account/data":
            page_index=int(account_page.group(1) or "1") if account_page else 1
            if page_index>100000:
                return self.reply(400,b"Invalid history page")
            brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
            if brief.get("commerce") is None:
                return self.reply(404,b"Not found")
            return portal.export(self) if self.path=="/account/data" else portal.get(self,page_index)
        paths={"/":("index.html","text/html"),"/index.html":("index.html","text/html"),"/style.css":("style.css","text/css")}
        if (ROOT/"forge-site-motion.js").is_file():
            paths["/forge-site-motion.js"]=("forge-site-motion.js","text/javascript")
        for bundle in ("forge-react-client.js","forge-vue-client.js","forge-next-client.js"):
            if (ROOT/bundle).is_file():
                paths["/"+bundle]=(bundle,"text/javascript")
        brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
        for page in brief.get("pages",[]):
            slug=page.get("slug","")
            if isinstance(slug,str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug) and slug!="index":
                paths["/"+slug+".html"]=(slug+".html","text/html")
        if self.path not in paths:
            return self.reply(404,b"Not found")
        name,kind=paths[self.path]
        target=ROOT/name
        if not target.is_file() or target.resolve().parent!=ROOT:
            return self.reply(404,b"Not found")
        self.reply(200,target.read_bytes(),kind+"; charset=utf-8")
    def do_POST(self):
        self.connection.settimeout(10)
        try:
            if not self.valid_host():
                return self.reply(403,b"Forbidden")
            if self.path in ("/account/register","/account/login","/account/logout","/account/password","/account/cancel-order","/account/close"):
                brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
                if brief.get("commerce") is None:
                    return self.reply(404,b"Not found")
                return portal.post(self)
            if self.path not in ("/request","/cart","/estimate") or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                raise ValueError()
            if self.headers.get("Origin") not in ("http://127.0.0.1:"+str(self.server.server_port),"http://localhost:"+str(self.server.server_port),None):
                return self.reply(403,b"Forbidden")
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length",[]))!=1:
                raise ValueError()
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=4096:
                raise ValueError()
            raw=self.rfile.read(size)
            if len(raw)!=size:
                raise ValueError()
            values=parse_qs(raw.decode(),max_num_fields=22 if self.path=="/cart" else 6,strict_parsing=True)
            if any(len(v)!=1 for v in values.values()):
                raise ValueError()
            data={k:v[0] for k,v in values.items()}
            brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
            if self.path=="/estimate":
                app=application_module.normalize(brief.get("application"),brief["items"])
                if app is None:
                    return self.reply(404,b"Not found")
                result=application_module.calculate(app,data)
                if self.headers.get("Accept")=="application/json":
                    return self.reply(200,json.dumps(result,ensure_ascii=False).encode(),"application/json; charset=utf-8")
                return self.reply(200,application_module.result_page(result).encode(),"text/html; charset=utf-8")
            config=commerce.normalize(brief["industry"],brief["items"],brief.get("commerce"),project_settings())
            if self.path=="/cart":
                if config is None or "request" not in brief.get("sections",[]):
                    raise ValueError()
                account=portal.identity(self)
                if account is not None and not portal.origin(self):
                    return self.reply(403,b"Forbidden")
                result=commerce.submit(ROOT/"requests.db",config,data,account_id=account)
                return self.reply(201,("Cart request recorded: "+str(result["id"])+". Estimated items total: "+commerce.money(result["total_minor"],result["currency"])+". Not a confirmed order or payment.").encode())
            if config is not None:
                raise ValueError()
            item=data.pop("item")
            name=data.pop("name")
            if item not in brief["items"] or "request" not in brief.get("sections",["request"]):
                raise ValueError()
            industry=brief["industry"]
            settings=normalize(industry,brief["items"],brief.get("business_settings"))
            rid=save_request(ROOT/"requests.db",name,item,industry,details_for(industry,data,settings,item))
            self.reply(201,("Request recorded: "+str(rid)+". Not a confirmed booking or order.").encode())
        except (ValueError,KeyError,UnicodeError,TimeoutError):
            self.reply(400,b"Invalid request")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8000)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--list-requests",action="store_true")
    group.add_argument("--operator",action="store_true")
    group.add_argument("--set-status",nargs=2,metavar=("ID","STATUS"))
    group.add_argument("--inventory",action="store_true")
    group.add_argument("--set-stock",nargs=2,metavar=("ITEM","QUANTITY"))
    group.add_argument("--calendar",action="store_true")
    group.add_argument("--history",type=int)
    group.add_argument("--reschedule",nargs=3,metavar=("ID","DATE","TIME"))
    group.add_argument("--booking-history",type=int)
    parser.add_argument("--provider",default=None)
    args=parser.parse_args()
    if args.operator:
        import getpass,sys
        from forge_operator import serve
        password=getpass.getpass("Operator session password (12+ characters): ")
        serve(ROOT,sys.modules[__name__],password,args.port)
    elif args.list_requests:
        print(json.dumps(list_requests(ROOT/"requests.db"),ensure_ascii=False,indent=2))
    elif args.set_status:
        set_status(ROOT/"requests.db",int(args.set_status[0]),args.set_status[1],project_settings())
        print("Request status updated")
    elif args.inventory:
        print(json.dumps(inventory(ROOT/"requests.db",project_settings()),ensure_ascii=False,indent=2))
    elif args.set_stock:
        print(json.dumps(inventory(ROOT/"requests.db",project_settings(),args.set_stock[0],int(args.set_stock[1])),ensure_ascii=False,indent=2))
    elif args.history is not None:
        print(json.dumps(history(ROOT/"requests.db",args.history),indent=2))
    elif args.reschedule:
        id_,date,time=args.reschedule
        print(json.dumps(reschedule(ROOT/"requests.db",int(id_),date,time,project_settings(),args.provider),indent=2))
    elif args.booking_history is not None:
        print(json.dumps(booking_history(ROOT/"requests.db",args.booking_history),indent=2))
    elif args.calendar:
        print(json.dumps(calendar(ROOT/"requests.db"),ensure_ascii=False,indent=2))
    else:
        with HTTPServer(("127.0.0.1",args.port),Handler) as server:
            server.serve_forever()
