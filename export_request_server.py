"""Standalone local request intake. No payments or confirmed bookings."""
import json
import argparse
import sqlite3
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs

ROOT=Path(__file__).resolve().parent
def save_request(db, name, item):
    if not 1<=len(name.strip())<=100 or not 1<=len(item.strip())<=200:
        raise ValueError("Invalid request")
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, name TEXT NOT NULL, item TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        return conn.execute("INSERT INTO requests(name,item) VALUES (?,?)",(name,item)).lastrowid

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        paths={"/":("index.html","text/html"),"/style.css":("style.css","text/css")}
        if self.path not in paths:
            return self.reply(404,b"Not found")
        name,kind=paths[self.path]
        self.reply(200,(ROOT/name).read_bytes(),kind+"; charset=utf-8")
    def do_POST(self):
        try:
            if self.path!="/request" or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                raise ValueError()
            if self.headers.get("Origin") not in ("http://127.0.0.1:"+str(self.server.server_port),None):
                return self.reply(403,b"Forbidden")
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=4096:
                raise ValueError()
            data=parse_qs(self.rfile.read(size).decode(),max_num_fields=4)
            item=data["item"][0]
            brief=json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
            if item not in brief["items"]:
                raise ValueError()
            rid=save_request(ROOT/"requests.db",data["name"][0],item)
            self.reply(201,("Request recorded: "+str(rid)+". Not a confirmed booking or order.").encode())
        except (ValueError,KeyError,UnicodeError):
            self.reply(400,b"Invalid request")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8000)
    args=parser.parse_args()
    with HTTPServer(("127.0.0.1",args.port),Handler) as server:
        server.serve_forever()
