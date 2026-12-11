"""Local customer identity; never associate old orders merely by email."""
import hashlib,hmac,re,secrets,sqlite3,time
from collections import deque
from html import escape
from http.cookies import SimpleCookie,CookieError
from urllib.parse import parse_qs
from forge_commerce import money
import json

COOKIE="forge_customer"
USERNAME=re.compile(r"[a-z0-9][a-z0-9_.-]{2,63}")
def schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS customer_account(id INTEGER PRIMARY KEY,username TEXT NOT NULL UNIQUE,salt BLOB NOT NULL,password_hash BLOB NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def valid(username,password):
    if not isinstance(username,str) or not USERNAME.fullmatch(username) or not isinstance(password,str) or not 12<=len(password)<=256:
        raise ValueError("Use lowercase username 3–64 characters and password 12–256 characters")
def derive(password,salt):
    return hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1)
def register(db,username,password):
    valid(username,password)
    salt=secrets.token_bytes(16)
    digest=derive(password,salt)
    with sqlite3.connect(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        if conn.execute("SELECT count(*) FROM customer_account").fetchone()[0]>=1000:
            raise ValueError("Local account limit reached")
        try:
            return conn.execute("INSERT INTO customer_account(username,salt,password_hash) VALUES (?,?,?)",(username,salt,digest)).lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Account unavailable") from None
def login(db,username,password):
    valid(username,password)
    with sqlite3.connect(db) as conn:
        schema(conn)
        row=conn.execute("SELECT id,salt,password_hash FROM customer_account WHERE username=?",(username,)).fetchone()
    supplied=derive(password,row[1] if row else b"\0"*16)
    if not row or not hmac.compare_digest(supplied,row[2]):
        raise PermissionError("Invalid credentials")
    return row[0]
def change_password(db,account,current,new):
    if not isinstance(current,str) or not 12<=len(current)<=256 or not isinstance(new,str) or not 12<=len(new)<=256 or current==new:
        raise ValueError("Choose a different password of 12–256 characters")
    with sqlite3.connect(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn)
        row=conn.execute("SELECT salt,password_hash FROM customer_account WHERE id=?",(account,)).fetchone()
        if not row or not hmac.compare_digest(derive(current,row[0]),row[1]):
            raise PermissionError("Invalid credentials")
        salt=secrets.token_bytes(16)
        conn.execute("UPDATE customer_account SET salt=?,password_hash=? WHERE id=?",(salt,derive(new,salt),account))

def page(title,body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+'</title><link rel="stylesheet" href="/style.css"></head><body><header><h1>'+escape(title)+'</h1><a href="/">Return to website</a></header><main>'+body+'</main></body></html>').encode()
class Portal:
    def __init__(self,db):
        self.db=db
        self.cookie_name=COOKIE+"_"+hashlib.sha256(str(db.resolve()).encode()).hexdigest()[:16]
        self.sessions={}
        self.attempts=deque()
    def current(self,handler):
        now=time.monotonic()
        for k in list(self.sessions):
            if self.sessions[k][0]<=now:
                self.sessions.pop(k,None)
        try:
            cookies=SimpleCookie(handler.headers.get("Cookie",""))
            token=cookies[self.cookie_name].value if self.cookie_name in cookies else ""
        except CookieError:
            return "",None
        key=hashlib.sha256(token.encode()).hexdigest()
        return key,self.sessions.get(key)
    def revoke_account_sessions(self,account):
        for key,session in list(self.sessions.items()):
            if session[1]==account:
                self.sessions.pop(key,None)
    def identity(self,handler):
        _,session=self.current(handler)
        return session[1] if session else None
    def origin(self,handler):
        return handler.headers.get_all("Origin",[])==["http://"+handler.headers["Host"]]
    def respond(self,handler,status,body=b"",cookie=None,location=None):
        handler.send_response(status)
        handler.send_header("Content-Type","text/html; charset=utf-8")
        handler.send_header("Content-Length",str(len(body)))
        handler.send_header("Cache-Control","no-store")
        handler.send_header("X-Content-Type-Options","nosniff")
        handler.send_header("Referrer-Policy","same-origin")
        handler.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        if cookie:
            handler.send_header("Set-Cookie",cookie)
        if location:
            handler.send_header("Location",location)
        handler.end_headers()
        handler.wfile.write(body)
    def redirect(self,handler,cookie=None):
        self.respond(handler,303,cookie=cookie,location="/account")
    def get(self,handler):
        key,session=self.current(handler)
        if not session:
            fields='<label>Username <input name="username" required minlength="3" maxlength="64" autocomplete="username" pattern="[a-z0-9][a-z0-9_.\\-]{2,63}"></label>'
            body='<p>Create a local account to see new cart requests placed while signed in. Existing guest orders cannot be claimed by email. No email verification or password recovery service is enabled.</p><h2>Sign in</h2><form action="/account/login" method="post">'+fields+'<label>Password <input type="password" name="password" required minlength="12" maxlength="256" autocomplete="current-password"></label><button>Sign in</button></form><h2>Create account</h2><form action="/account/register" method="post">'+fields+'<label>Password <input type="password" name="password" required minlength="12" maxlength="256" autocomplete="new-password"></label><button>Create local account</button></form>'
            return self.respond(handler,200,page("Customer account",body))
        account=session[1]
        with sqlite3.connect(self.db) as conn:
            schema(conn)
            row=conn.execute("SELECT username FROM customer_account WHERE id=?",(account,)).fetchone()
            if not row:
                self.sessions.pop(key,None)
                return self.redirect(handler,self.cookie_name+"=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0")
            orders=[]
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cart_order'").fetchone() and "account_id" in {r[1] for r in conn.execute("PRAGMA table_info(cart_order)")}:
                orders=conn.execute("SELECT id,currency,total_minor,status,created_at,lines FROM cart_order WHERE account_id=? ORDER BY id DESC",(account,)).fetchall()
        body='<p>Signed in as '+escape(row[0])+'</p><form action="/account/logout" method="post"><input type="hidden" name="csrf" value="'+escape(session[2],quote=True)+'"><button>Sign out</button></form><h2>My cart requests</h2>'
        csrf='<input type="hidden" name="csrf" value="'+escape(session[2],quote=True)+'">'
        if not orders:
            body+='<p>No account-owned orders yet.</p>'
        for i,c,t,s,d,raw in orders:
            body+='<article><h3>Cart #'+str(i)+'</h3><p>'+escape(money(t,c)+" — "+s+" — "+d)+'</p><ul>'
            for line in json.loads(raw):
                body+='<li>'+escape(line["item"]+" / "+line["label"]+" × "+str(line["quantity"])+" — "+money(line["price_minor"],c))+'</li>'
            body+='</ul>'
            if s=="pending":
                body+='<form action="/account/cancel-order" method="post">'+csrf+'<input type="hidden" name="order" value="'+str(i)+'"><button>Cancel pending cart '+str(i)+'</button></form>'
            body+='</article>'
        body+='<h2>Change password</h2><form action="/account/password" method="post">'+csrf+'<label>Current password <input type="password" name="current" autocomplete="current-password" minlength="12" maxlength="256" required></label><label>New password <input type="password" name="new" autocomplete="new-password" minlength="12" maxlength="256" required></label><button>Change password and sign out everywhere</button></form>'
        self.respond(handler,200,page("Customer account",body))
    def post(self,handler):
        try:
            if not self.origin(handler):
                return self.respond(handler,403)
            if handler.headers.get("Transfer-Encoding") or len(handler.headers.get_all("Content-Length",[]))!=1 or handler.headers.get_content_type()!="application/x-www-form-urlencoded":
                raise ValueError()
            size=int(handler.headers["Content-Length"])
            if not 0<size<=4096:
                raise ValueError()
            raw=handler.rfile.read(size)
            if len(raw)!=size:
                raise ValueError()
            data=parse_qs(raw.decode("utf-8"),max_num_fields=3,strict_parsing=True,keep_blank_values=True)
            if any(len(v)!=1 for v in data.values()):
                raise ValueError()
            data={k:v[0] for k,v in data.items()}
            key,session=self.current(handler)
            if handler.path=="/account/logout":
                if not session or set(data)!={"csrf"} or not hmac.compare_digest(data["csrf"],session[2]):
                    return self.respond(handler,403)
                self.sessions.pop(key,None)
                return self.redirect(handler,self.cookie_name+"=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0")
            if handler.path in ("/account/password","/account/cancel-order"):
                if not session or not hmac.compare_digest(data.get("csrf",""),session[2]):
                    return self.respond(handler,403)
                if handler.path=="/account/cancel-order":
                    if set(data)!={"csrf","order"} or not re.fullmatch(r"[1-9][0-9]{0,17}",data["order"]):
                        raise ValueError()
                    from forge_commerce import cancel_pending_owned
                    cancel_pending_owned(self.db,session[1],int(data["order"]))
                    return self.redirect(handler)
                if set(data)!={"csrf","current","new"}:
                    raise ValueError()
                now=time.monotonic()
                while self.attempts and self.attempts[0]<=now-60:
                    self.attempts.popleft()
                if len(self.attempts)>=8:
                    return self.respond(handler,429)
                self.attempts.append(now)
                change_password(self.db,session[1],data["current"],data["new"])
                self.revoke_account_sessions(session[1])
                return self.redirect(handler,self.cookie_name+"=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0")
            if handler.path not in ("/account/register","/account/login") or set(data)!={"username","password"}:
                raise ValueError()
            now=time.monotonic()
            while self.attempts and self.attempts[0]<=now-60:
                self.attempts.popleft()
            if len(self.attempts)>=8 or len(self.sessions)>=100:
                return self.respond(handler,429,page("Account temporarily unavailable",'<p>Retry later.</p>'))
            self.attempts.append(now)
            account=(register if handler.path=="/account/register" else login)(self.db,data["username"],data["password"])
            self.sessions.pop(key,None)
            token=secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(token.encode()).hexdigest()]=(now+3600,account,secrets.token_urlsafe(32))
            return self.redirect(handler,self.cookie_name+"="+token+"; Path=/; HttpOnly; SameSite=Strict; Max-Age=3600")
        except (ValueError,PermissionError,UnicodeError,TimeoutError):
            self.respond(handler,400,page("Account request not applied",'<p>Invalid or unavailable account details.</p><a href="/account">Return to account</a>'))
