"""Separate local operator server for a generated website; no public customer admin routes."""
import hashlib,hmac,secrets,time,json
import datetime as dt
import forge_commerce as commerce
from collections import deque
from html import escape
from http.cookies import SimpleCookie,CookieError
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs,urlsplit
from collections import Counter

COOKIE="forge_operator"
def page(title,body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+'</title><style>body{font:16px/1.5 system-ui;margin:auto;max-width:70rem;padding:1rem;color:#17212b;background:#fff}article,section{border:1px solid #bbb;border-radius:8px;margin:1rem 0;padding:1rem;overflow-wrap:anywhere}label{display:block;margin:.5rem 0}input,select,button{font:inherit;max-width:100%;padding:.5rem;box-sizing:border-box}button{min-height:44px;background:#17212b;color:white;border:0}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#115e59}:focus-visible{outline:3px solid #115e59;outline-offset:3px}</style></head><body><main><h1>'+escape(title)+'</h1>'+body+'</main></body></html>').encode()
def hidden(name,value):
    return '<input type="hidden" name="'+escape(name,quote=True)+'" value="'+escape(str(value),quote=True)+'">'
def handler(root,api,password):
    if not isinstance(password,str) or not 12<=len(password)<=256:
        raise ValueError("Operator password must be 12–256 characters")
    salt=secrets.token_bytes(16)
    password_hash=hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1)
    del password
    sessions={}
    attempts=deque()
    db=root/"requests.db"
    cookie_name=COOKIE+"_"+hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:16]
    class Operator(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
        def reply(self,status,body=b"",cookie=None,location=None):
            self.send_response(status)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","same-origin")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            if cookie:
                self.send_header("Set-Cookie",cookie)
            if location:
                self.send_header("Location",location)
            self.end_headers()
            self.wfile.write(body)
        def valid_host(self):
            return len(self.headers.get_all("Host",[]))==1 and self.headers["Host"] in ("127.0.0.1:"+str(self.server.server_port),"localhost:"+str(self.server.server_port))
        def session(self):
            now=time.monotonic()
            for key in list(sessions):
                if sessions[key][0]<=now:
                    sessions.pop(key,None)
            try:
                cookies=SimpleCookie(self.headers.get("Cookie",""))
                value=cookies[cookie_name].value if cookie_name in cookies else ""
            except CookieError:
                return "",None
            return value,sessions.get(value)
        def redirect(self,cookie=None):
            self.reply(303,cookie=cookie,location="/")
        def login_page(self,status=200,note=""):
            body=("<p>"+escape(note)+"</p>" if note else "")+'<p>Local operator access only. Customer website runs separately.</p><form action="/login" method="post"><label>Operator password <input name="password" type="password" required maxlength="256" autocomplete="current-password"></label><button>Sign in</button></form>'
            self.reply(status,page("Business operator",body))
        def do_GET(self):
            if not self.valid_host():
                return self.reply(403)
            path=urlsplit(self.path)
            if path.path not in ("/","/retention","/schedule","/contact-history"):
                return self.reply(404)
            _,session=self.session()
            if not session:
                return self.login_page()
            if path.path=="/contact-history":
                try:
                    args=parse_qs(path.query,max_num_fields=3,strict_parsing=True,keep_blank_values=True)
                    if set(args)-{"id","status","page"} or "id" not in args or any(len(v)!=1 for v in args.values()):
                        raise ValueError()
                    cid=int(args["id"][0])
                    state=args.get("status",["all"])[0]
                    number=int(args.get("page",["1"])[0])
                    if not 1<=number<=100000:
                        raise ValueError()
                    brief=json.loads((root/"project.json").read_text(encoding="utf-8"))
                    config=commerce.normalize(brief["industry"],brief["items"],brief.get("commerce"),api.project_settings())
                    if config is None:
                        raise LookupError()
                    report=commerce.contact_orders(db,config,cid,state,50,(number-1)*50)
                except (ValueError,KeyError):
                    return self.reply(400,page("Invalid contact history filter",'<a href="/">Return to inbox</a>'))
                except LookupError:
                    return self.reply(404,page("Contact unavailable",'<a href="/">Return to inbox</a>'))
                contact=report["contact"]
                body='<p><a href="/">Return to inbox</a></p><p>Local contact grouping by supplied email; not verified account identity. Read-only cart requests, not paid orders.</p><p>'+escape(contact["name"]+" — "+contact["email"]+" — "+contact["label"])+'</p><form method="get" action="/contact-history">'+hidden("id",cid)+'<label>Contact cart status <select name="status">'+"".join('<option'+(" selected" if s==state else "")+'>'+s+'</option>' for s in ("all","pending","accepted","declined","cancelled","fulfilled"))+'</select></label><button>Filter contact carts</button></form><p>'+str(report["total"])+' matching carts</p>'
                for order in report["rows"]:
                    body+='<article><h2>Cart #'+str(order["id"])+'</h2><p>'+escape(order["status"]+" — "+order["created_at"])+'</p><ul>'
                    for line in order["lines"]:
                        body+='<li>'+escape(line["item"]+" — "+line["label"]+" × "+str(line["quantity"])+" — "+commerce.money(line["price_minor"]*line["quantity"],order["currency"]))+'</li>'
                    body+='</ul><p>Estimated items total: '+escape(commerce.money(order["total_minor"],order["currency"]))+'</p></article>'
                body+='<nav aria-label="Contact history pages"><p>Page '+str(number)+'</p>'
                prefix='/contact-history?id='+str(cid)+'&amp;status='+state+'&amp;page='
                if number>1:
                    body+='<a href="'+prefix+str(number-1)+'">Previous contact history</a> '
                if report["total"]>number*50 and number<100000:
                    body+='<a href="'+prefix+str(number+1)+'">Next contact history</a>'
                return self.reply(200,page("Contact cart history",body+'</nav>'))
            if path.path=="/schedule":
                try:
                    args=parse_qs(path.query,max_num_fields=4,strict_parsing=True,keep_blank_values=True)
                    if set(args)-{"day","status","page","provider"} or any(len(v)!=1 for v in args.values()):
                        raise ValueError()
                    day=args.get("day",[dt.date.today().isoformat()])[0]
                    state=args.get("status",["all"])[0]
                    number=int(args.get("page",["1"])[0])
                    if not 1<=number<=100000:
                        raise ValueError()
                    # Opaque filter values keep provider names out of URLs/logs.
                    options={"all":None,"unassigned":""}
                    for name in api.project_settings().get("providers",{}):
                        options["p-"+hashlib.sha256(name.encode("utf-8")).hexdigest()]=name
                    selected=args.get("provider",["all"])[0]
                    if selected not in options:
                        raise ValueError()
                    report=api.request_day(db,day,state,50,(number-1)*50,options[selected])
                except (ValueError,KeyError):
                    return self.reply(400,page("Invalid schedule filter",'<a href="/">Return to inbox</a>'))
                body='<p><a href="/">Return to inbox</a></p><p>Business server local dates and times. Accepted and fulfilled entries use recorded allocations when available. Pending requests are not confirmed; older entries without allocation have unknown duration. This is not an availability calendar.</p><form method="get" action="/schedule"><label>Schedule date <input name="day" type="date" required value="'+escape(day,quote=True)+'"></label><label>Schedule status <select name="status">'+"".join('<option'+(" selected" if s==state else "")+'>'+s+'</option>' for s in ("all","pending","accepted","fulfilled"))+'</select></label><label>Schedule provider <select name="provider">'+"".join('<option value="'+key+'"'+(" selected" if key==selected else "")+'>'+escape("All providers (including historical)" if value is None else "Unassigned" if value=="" else value)+'</option>' for key,value in options.items())+'</select></label><button>View schedule</button></form><p>'+str(report["total"])+' matching schedule entries</p>'
                for row in report["rows"]:
                    body+='<article><h2>Request #'+str(row["id"])+' — '+escape(row["item"])+'</h2><p>'+escape(row["status"])+' · '+escape(str(row["start"]))+' — '+escape(str(row["end"]) if row["recorded"] else "End not recorded")+'</p>'
                    if row["provider"]:
                        body+='<p>Provider: '+escape(str(row["provider"]))+'</p>'
                    body+='</article>'
                body+='<nav aria-label="Schedule pages"><p>Page '+str(number)+'</p>'
                prefix='/schedule?day='+day+'&amp;status='+state+'&amp;provider='+selected+'&amp;page='
                if number>1:
                    body+='<a href="'+prefix+str(number-1)+'">Previous schedule page</a> '
                if report["total"]>number*50 and number<100000:
                    body+='<a href="'+prefix+str(number+1)+'">Next schedule page</a>'
                return self.reply(200,page("Daily booking schedule",body+'</nav>'))
            if path.path=="/retention":
                try:
                    args=parse_qs(path.query,max_num_fields=1,strict_parsing=True)
                    if set(args)-{"days"} or any(len(v)!=1 for v in args.values()):
                        raise ValueError()
                    report=commerce.retention_review(db,int(args.get("days",["365"])[0]))
                except (ValueError,KeyError):
                    return self.reply(400,page("Invalid review window",'<a href="/">Return to inbox</a>'))
                body='<p><a href="/">Return to inbox</a></p><p>Read-only review of closed carts by last recorded status transition. Age alone does not authorize deletion; confirm business, legal and accounting obligations separately. No records are changed.</p><form method="get" action="/retention"><label>Review age <select name="days">'+"".join('<option value="'+str(n)+'"'+(" selected" if n==report["days"] else "")+'>'+str(n)+' days</option>' for n in commerce.RETENTION_WINDOWS)+'</select></label><button>Review retention</button></form><dl>'
                for label,key in (("Older closed carts","older"),("Account-linked","account_linked"),("Unlinked or guest","unlinked"),("Unknown closure date (excluded)","unknown_closure"),("Active carts (excluded)","active")):
                    body+="<dt>"+label+"</dt><dd>"+str(report[key])+"</dd>"
                body+='</dl><h2>Oldest matching carts (up to 25)</h2>'
                if not report["sample"]:
                    body+="<p>No matching closed carts.</p>"
                for row in report["sample"]:
                    body+='<p>Cart #'+str(row["id"])+' — '+escape(row["status"])+' — '+escape(row["closed_at"])+' UTC — '+("account-linked" if row["account_linked"] else "unlinked or guest")+'</p>'
                return self.reply(200,page("Cart retention review",body))
            try:
                query=parse_qs(path.query,max_num_fields=4,strict_parsing=True)
                if set(query)-{"status","page","contacts","contact_label"} or any(len(v)!=1 for v in query.values()):
                    raise ValueError()
                state_filter=query.get("status",["all"])[0]
                page_index=int(query.get("page",["1"])[0])
                contact_index=int(query.get("contacts",["1"])[0])
                contact_filter=query.get("contact_label",["all"])[0]
                if contact_filter not in ("all",*commerce.CONTACT_LABELS):
                    raise ValueError()
                if state_filter not in ("all","pending","accepted","declined","cancelled","fulfilled") or not 1<=page_index<=100000 or not 1<=contact_index<=100000:
                    raise ValueError()
            except ValueError:
                return self.reply(400,page("Invalid filter",'<a href="/">Return to inbox</a>'))
            csrf=hidden("csrf",session[1])
            body='<form action="/logout" method="post">'+csrf+'<button>Sign out</button></form><p>Requests require manual review. No payment or customer notification is sent.</p>'
            settings=api.project_settings()
            brief=json.loads((root/"project.json").read_text(encoding="utf-8"))
            config=commerce.normalize(brief["industry"],brief["items"],brief.get("commerce"),settings)
            offset=(page_index-1)*50
            request_page=api.request_page(db,state_filter,50,offset)
            cart_page=commerce.order_page(db,config,state_filter,50,offset) if config else {"rows":[],"counts":{},"total":0}
            counts=Counter(request_page["counts"])
            counts.update(cart_page["counts"])
            body+='<section><h2>Order and request overview</h2><p>Recorded requests, not revenue or confirmed payments.</p><ul>'+"".join('<li>'+state+': '+str(counts[state])+'</li>' for state in ("pending","accepted","declined","cancelled","fulfilled"))+'</ul><form method="get" action="/">'+hidden("contacts",contact_index)+hidden("contact_label",contact_filter)+'<label>Filter request and cart status <select name="status" aria-label="Filter request and cart status">'+"".join('<option'+(" selected" if state==state_filter else "")+'>'+state+'</option>' for state in ("all","pending","accepted","declined","cancelled","fulfilled"))+'</select></label><button>Apply status filter</button></form></section>'
            body+='<section><h2>Request inbox</h2><p><a href="/schedule">Daily booking schedule</a></p><p>'+str(request_page["total"])+' matching requests</p>'
            for r in request_page["rows"]:
                item=escape(r["item"]);name=escape(r["name"]);state=r["status"]
                body+='<article><h3>Request #'+str(r["id"])+' — '+item+'</h3><p>'+name+' · '+escape(state)+'</p><dl>'
                for k,v in r["details"].items():
                    body+="<dt>"+escape(str(k))+"</dt><dd>"+escape(str(v))+"</dd>"
                body+="</dl>"
                choices={"pending":("accepted","declined","cancelled"),"accepted":("cancelled","fulfilled")}.get(state,())
                if choices:
                    body+='<form action="/status" method="post">'+csrf+hidden("id",r["id"])+'<label>New status <select name="status">'+"".join('<option value="'+x+'">'+x+'</option>' for x in choices)+'</select></label><button>Update request '+str(r["id"])+'</button></form>'
                if state in {"pending","accepted"} and "date" in r["details"]:
                    body+='<form action="/reschedule" method="post">'+csrf+hidden("id",r["id"])+'<label>New date <input name="date" type="date" required value="'+escape(r["details"]["date"],quote=True)+'"></label><label>New time <input name="time" type="time" required value="'+escape(r["details"]["time"],quote=True)+'"></label>'
                    if settings.get("providers"):
                        body+='<label>Provider <select name="provider" required>'+"".join('<option value="'+escape(n,quote=True)+'"'+(" selected" if n==r["details"].get("provider") else "")+'>'+escape(n)+'</option>' for n,p in settings["providers"].items() if r["item"] in p["services"])+'</select></label>'
                    body+='<button>Reschedule request '+str(r["id"])+'</button></form>'
                events=api.history(db,r["id"])
                changes=api.booking_history(db,r["id"])
                if events or changes:
                    body+='<details><summary>Request history</summary><ul>'+"".join('<li>'+escape(e["created_at"]+" — "+e["previous"]+" → "+e["status"])+'</li>' for e in events)+"".join('<li>'+escape(e["created_at"]+" — "+str(e["previous"])+" → "+str(e["current"]))+'</li>' for e in changes)+'</ul></details>'
                body+="</article>"
            body+="</section>"
            if settings.get("stock"):
                body+='<section><h2>Stock</h2>'
                for item,qty in api.inventory(db,settings).items():
                    if item not in settings["stock"]:
                        continue
                    body+='<form action="/stock" method="post">'+csrf+hidden("item",item)+'<label>'+escape(item)+' available quantity <input type="number" name="quantity" min="0" max="1000000" required value="'+str(qty)+'"></label><button>Adjust '+escape(item)+'</button></form>'
                body+="</section>"
            if config:
                body+='<section><h2>Cart orders</h2><p><a href="/retention">Review cart retention</a></p><p>'+str(cart_page["total"])+' matching carts</p>'
                for order in cart_page["rows"]:
                    body+='<article><h3>Cart #'+str(order["id"])+'</h3><p>'+escape(order["name"]+" — "+order["email"]+" — "+order["status"])+'</p><ul>'
                    for line in order["lines"]:
                        body+='<li>'+escape(line["item"]+" — "+line["label"]+" × "+str(line["quantity"])+" — "+commerce.money(line["price_minor"]*line["quantity"],order["currency"]))+'</li>'
                    body+='</ul><p>Estimated items total: '+escape(commerce.money(order["total_minor"],order["currency"]))+'</p>'
                    choices=sorted(commerce.TRANSITIONS.get(order["status"],set()))
                    if choices:
                        body+='<form action="/cart-status" method="post">'+csrf+hidden("id",order["id"])+'<label>Cart status <select name="status">'+"".join('<option>'+v+'</option>' for v in choices)+'</select></label><button>Update cart '+str(order["id"])+'</button></form>'
                    body+='<ul>'+"".join('<li>'+escape(e["previous"]+" → "+e["status"]+" · "+e["created_at"])+'</li>' for e in commerce.history(db,config,order["id"]))+'</ul></article>'
                body+='</section><section><h2>Variant inventory</h2>'
                for sku,qty in commerce.stock(db,config).items():
                    body+='<form action="/cart-stock" method="post">'+csrf+hidden("sku",sku)+'<label>'+escape(sku)+' available quantity <input name="quantity" type="number" min="0" max="1000000" required value="'+str(qty)+'"></label><button>Adjust variant '+escape(sku)+'</button></form>'
                    events=commerce.stock_history(db,config,sku)
                    if events:
                        body+='<details><summary>Stock history — '+escape(sku)+'</summary><ul>'+"".join('<li>'+escape(str(e["previous"])+" → "+str(e["current"])+" · "+e["reason"]+(" · Cart #"+str(e["order_id"]) if e["order_id"] is not None else "")+" · "+e["created_at"])+'</li>' for e in events)+'</ul></details>'
                body+='</section><section><h2>Customer directory</h2><p>Local order contacts only; email addresses are not verified identities. Keep notes relevant to order administration; do not include sensitive information.</p>'
                contact_offset=(contact_index-1)*50
                contacts=commerce.contact_page(db,config,50,contact_offset,contact_filter,session[2])
                body+='<form method="post" action="/contact-search">'+csrf+hidden("status",state_filter)+hidden("page",page_index)+hidden("contact_label",contact_filter)+'<label>Search contact name or email <input name="search" maxlength="254" value="'+escape(session[2],quote=True)+'"></label><button>Search contacts</button><button name="clear" value="yes">Clear contact search</button></form><p>Search is stored only for this operator session; not in the URL or database. Unicode case-insensitive literal matching; accents remain significant.</p>'
                body+='<form method="get" action="/">'+hidden("status",state_filter)+hidden("page",page_index)+'<label>Filter contact label <select name="contact_label" aria-label="Filter contact label">'+"".join('<option'+(" selected" if tag==contact_filter else "")+'>'+tag+'</option>' for tag in ("all",*commerce.CONTACT_LABELS))+'</select></label><button>Apply contact filter</button></form>'
                body+="<p>"+str(contacts["total"])+" contacts · Page "+str(contact_index)+"</p>"
                for c in contacts["rows"]:
                    body+='<article><h3>Contact #'+str(c["id"])+'</h3><p>'+escape(c["name"]+" — "+c["email"]+" — "+str(c["requests"])+" requests")+'</p><p><a href="/contact-history?id='+str(c["id"])+'">View cart history for contact '+str(c["id"])+'</a></p><form action="/contact" method="post">'+csrf+hidden("id",c["id"])+hidden("revision",c["revision"])+'<label>Contact label <select name="label" aria-label="Contact label for contact '+str(c["id"])+'">'+"".join('<option'+(" selected" if label==c["label"] else "")+'>'+label+'</option>' for label in commerce.CONTACT_LABELS)+'</select></label><label>Operator note <textarea name="note" aria-label="Operator note for contact '+str(c["id"])+'" maxlength="1000">'+escape(c["note"])+'</textarea></label><button>Save contact '+str(c["id"])+'</button></form><form action="/contact-clear-notes" method="post">'+csrf+hidden("id",c["id"])+hidden("revision",c["revision"])+'<label><input type="checkbox" name="confirm" value="yes" required> Clear current and historical notes for contact '+str(c["id"])+' only</label><button>Clear notes for contact '+str(c["id"])+'</button></form></article>'
                body+='<nav aria-label="Contact pages">'
                if contact_index>1:
                    body+='<a href="/?status='+state_filter+'&amp;page='+str(page_index)+'&amp;contacts='+str(contact_index-1)+'&amp;contact_label='+contact_filter+'">Previous contacts</a> '
                if contacts["total"]>contact_offset+50 and contact_index<100000:
                    body+='<a href="/?status='+state_filter+'&amp;page='+str(page_index)+'&amp;contacts='+str(contact_index+1)+'&amp;contact_label='+contact_filter+'">Next contacts</a>'
                body+='</nav></section>'
            body+='<nav aria-label="Order pages"><p>Page '+str(page_index)+'</p>'
            if page_index>1:
                body+='<a href="/?status='+state_filter+'&amp;page='+str(page_index-1)+'&amp;contacts='+str(contact_index)+'&amp;contact_label='+contact_filter+'">Previous page</a> '
            if max(request_page["total"],cart_page["total"])>offset+50 and page_index<100000:
                body+='<a href="/?status='+state_filter+'&amp;page='+str(page_index+1)+'&amp;contacts='+str(contact_index)+'&amp;contact_label='+contact_filter+'">Next page</a>'
            body+='</nav>'
            self.reply(200,page("Business operator",body))
        def do_POST(self):
            try:
                if not self.valid_host() or self.headers.get_all("Origin",[])!=["http://"+self.headers["Host"]]:
                    return self.reply(403)
                if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length",[]))!=1 or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                    raise ValueError()
                size=int(self.headers["Content-Length"])
                if not 0<size<=8192:
                    raise ValueError()
                raw=self.rfile.read(size)
                if len(raw)!=size:
                    raise ValueError()
                values=parse_qs(raw.decode("utf-8"),max_num_fields=8,strict_parsing=True,keep_blank_values=True)
                if any(len(v)!=1 for v in values.values()):
                    raise ValueError()
                fields={k:v[0] for k,v in values.items()}
                key,session=self.session()
                if self.path=="/login":
                    if set(fields)!={"password"} or len(fields["password"])>256:
                        raise ValueError()
                    now=time.monotonic()
                    while attempts and attempts[0]<=now-60:
                        attempts.popleft()
                    if len(attempts)>=5:
                        return self.login_page(429,"Too many login attempts; retry after one minute.")
                    attempts.append(now)
                    supplied=hashlib.scrypt(fields["password"].encode(),salt=salt,n=16384,r=8,p=1)
                    if not hmac.compare_digest(supplied,password_hash):
                        return self.login_page(403,"Invalid operator password.")
                    if key:
                        sessions.pop(key,None)
                    if len(sessions)>=20:
                        return self.login_page(429,"Too many operator sessions.")
                    key=secrets.token_urlsafe(32)
                    sessions[key]=(now+3600,secrets.token_urlsafe(32),"")
                    attempts.clear()
                    return self.redirect(cookie_name+"="+key+"; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600")
                if not session or not hmac.compare_digest(fields.pop("csrf",""),session[1]):
                    return self.reply(403)
                if self.path=="/logout" and not fields:
                    sessions.pop(key,None)
                    return self.redirect(cookie_name+"=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
                if self.path=="/contact-search":
                    if set(fields) not in ({"status","page","contact_label","search"},{"status","page","contact_label","search","clear"}):
                        raise ValueError()
                    status,label=fields["status"],fields["contact_label"]
                    number=int(fields["page"])
                    search=fields["search"]
                    if status not in ("all","pending","accepted","declined","cancelled","fulfilled") or label not in ("all",*commerce.CONTACT_LABELS) or not 1<=number<=100000 or len(search)>254 or any(ord(ch)<32 or ord(ch)==127 for ch in search) or fields.get("clear","yes")!="yes":
                        raise ValueError()
                    sessions[key]=(session[0],session[1],"" if "clear" in fields else search.strip())
                    return self.reply(303,location="/?status="+status+"&page="+str(number)+"&contact_label="+label)
                settings=api.project_settings()
                if self.path=="/status" and set(fields)=={"id","status"}:
                    api.set_status(db,int(fields["id"]),fields["status"],settings)
                elif self.path=="/reschedule" and set(fields) in ({"id","date","time"},{"id","date","time","provider"}):
                    api.reschedule(db,int(fields["id"]),fields["date"],fields["time"],settings,fields.get("provider"))
                elif self.path=="/stock" and set(fields)=={"item","quantity"}:
                    api.inventory(db,settings,fields["item"],int(fields["quantity"]))
                elif self.path in ("/cart-status","/cart-stock","/contact","/contact-clear-notes"):
                    brief=json.loads((root/"project.json").read_text(encoding="utf-8"))
                    config=commerce.normalize(brief["industry"],brief["items"],brief.get("commerce"),settings)
                    if not config:
                        raise ValueError()
                    if self.path=="/cart-status" and set(fields)=={"id","status"}:
                        commerce.transition(db,config,int(fields["id"]),fields["status"])
                    elif self.path=="/cart-stock" and set(fields)=={"sku","quantity"}:
                        commerce.stock(db,config,fields["sku"],int(fields["quantity"]))
                    elif self.path=="/contact" and set(fields)=={"id","revision","label","note"}:
                        commerce.update_contact(db,config,int(fields["id"]),int(fields["revision"]),fields["label"],fields["note"])
                    elif self.path=="/contact-clear-notes" and set(fields)=={"id","revision","confirm"} and fields["confirm"]=="yes":
                        commerce.clear_contact_notes(db,config,int(fields["id"]),int(fields["revision"]))
                    else:
                        raise ValueError()
                else:
                    raise ValueError()
                self.redirect()
            except (ValueError,KeyError,UnicodeError,TimeoutError):
                self.reply(400,page("Request not applied",'<p>The operation was invalid or unavailable. Existing records were preserved.</p><a href="/">Return to inbox</a>'))
    return Operator

def serve(root,api,password,port):
    with HTTPServer(("127.0.0.1",port),handler(root,api,password)) as server:
        print("Local operator: http://127.0.0.1:"+str(server.server_port),flush=True)
        server.serve_forever()
