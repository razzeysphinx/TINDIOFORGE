"""Standalone local business request inbox; no payments or automatic confirmations."""
import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs

ROOT=Path(__file__).resolve().parent

def schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, name TEXT NOT NULL, item TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    columns={r[1] for r in conn.execute("PRAGMA table_info(requests)")}
    for column,definition in (("industry","TEXT NOT NULL DEFAULT 'legacy'"),("details","TEXT NOT NULL DEFAULT '{}'"),("status","TEXT NOT NULL DEFAULT 'pending'")):
        if column not in columns:
            conn.execute("ALTER TABLE requests ADD COLUMN "+column+" "+definition)

def save_request(db,name,item,industry="legacy",details=None):
    if not isinstance(name,str) or not isinstance(item,str) or not 1<=len(name.strip())<=100 or not 1<=len(item.strip())<=200:
        raise ValueError("Invalid request")
    with sqlite3.connect(db) as conn:
        schema(conn)
        return conn.execute("INSERT INTO requests(name,item,industry,details) VALUES (?,?,?,?)",(name.strip(),item,industry,json.dumps(details or {},ensure_ascii=False))).lastrowid

def details_for(industry,data):
    expected={"restaurant":{"date","time","party"},"clinic":{"date","time"},"retail":{"quantity"}}
    if industry not in expected or set(data)!=expected[industry]:
        raise ValueError("Invalid industry fields")
    result={}
    if industry in ("restaurant","clinic"):
        day=dt.date.fromisoformat(data["date"])
        when=dt.time.fromisoformat(data["time"])
        if when.tzinfo is not None or day<dt.date.today() or day>dt.date.today()+dt.timedelta(days=365):
            raise ValueError("Invalid requested date")
        result.update(date=day.isoformat(),time=when.isoformat(timespec="minutes"))
    if industry in ("restaurant","retail"):
        field="party" if industry=="restaurant" else "quantity"
        value=int(data[field])
        if not 1<=value<=(20 if field=="party" else 100):
            raise ValueError("Invalid quantity")
        result[field]=value
    return result

def list_requests(db):
    with sqlite3.connect(db) as conn:
        schema(conn)
        return [dict(id=i,name=n,item=item,industry=industry,details=json.loads(details),status=status,created_at=created) for i,n,item,industry,details,status,created in conn.execute("SELECT id,name,item,industry,details,status,created_at FROM requests ORDER BY id")]

def set_status(db,id_,status):
    if status not in {"accepted","declined"}:
        raise ValueError("Invalid status")
    with sqlite3.connect(db) as conn:
        schema(conn)
        if conn.execute("UPDATE requests SET status=? WHERE id=? AND status='pending'",(status,id_)).rowcount!=1:
            raise ValueError("Pending request not found")

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)
    def valid_host(self):
        return self.headers.get("Host","") in ("127.0.0.1:"+str(self.server.server_port),"localhost:"+str(self.server.server_port))
    def do_GET(self):
        if not self.valid_host():
            return self.reply(403,b"Forbidden")
        paths={"/":("index.html","text/html"),"/style.css":("style.css","text/css")}
        if self.path not in paths:
            return self.reply(404,b"Not found")
        name,kind=paths[self.path]
        self.reply(200,(ROOT/name).read_bytes(),kind+"; charset=utf-8")
    def do_POST(self):
        self.connection.settimeout(10)
        try:
            if not self.valid_host():
                return self.reply(403,b"Forbidden")
            if self.path!="/request" or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                raise ValueError()
            if self.headers.get("Origin") not in ("http://127.0.0.1:"+str(self.server.server_port),"http://localhost:"+str(self.server.server_port),None):
                return self.reply(403,b"Forbidden")
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=4096:
                raise ValueError()
            values=parse_qs(self.rfile.read(size).decode(),max_num_fields=6,strict_parsing=True)
            if any(len(v)!=1 for v in values.values()):
                raise ValueError()
            data={k:v[0] for k,v in values.items()}
            item=data.pop("item")
            name=data.pop("name")
            brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
            if item not in brief["items"] or "request" not in brief.get("sections",["request"]):
                raise ValueError()
            industry=brief["industry"]
            rid=save_request(ROOT/"requests.db",name,item,industry,details_for(industry,data))
            self.reply(201,("Request recorded: "+str(rid)+". Not a confirmed booking or order.").encode())
        except (ValueError,KeyError,UnicodeError,TimeoutError):
            self.reply(400,b"Invalid request")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8000)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--list-requests",action="store_true")
    group.add_argument("--set-status",nargs=2,metavar=("ID","STATUS"))
    args=parser.parse_args()
    if args.list_requests:
        print(json.dumps(list_requests(ROOT/"requests.db"),ensure_ascii=False,indent=2))
    elif args.set_status:
        set_status(ROOT/"requests.db",int(args.set_status[0]),args.set_status[1])
        print("Request status updated")
    else:
        with HTTPServer(("127.0.0.1",args.port),Handler) as server:
            server.serve_forever()
