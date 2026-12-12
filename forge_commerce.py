"""Local multi-item order requests and variant inventory; no payments or automatic confirmations."""
import json,re,sqlite3,unicodedata
from html import escape
from contextlib import closing
from pathlib import Path
SKU=re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
EMAIL=re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
TRANSITIONS={"pending":{"accepted","declined","cancelled"},"accepted":{"fulfilled","cancelled"}}
def normalize(industry,items,config,settings):
    if config is None:
        return None
    if industry!="retail" or settings.get("stock") or not isinstance(config,dict) or set(config)!={"currency","variants"}:
        raise ValueError("Cart requires retail and separate variant stock; remove single-item stock")
    currency,variants=config["currency"],config["variants"]
    if currency not in ("PHP","USD","EUR","GBP","SGD","AUD","CAD") or not isinstance(variants,list) or not 1<=len(variants)<=20:
        raise ValueError("Invalid cart configuration")
    seen=set()
    for v in variants:
        if not isinstance(v,dict) or set(v)!={"sku","item","label","price_minor","stock"}:
            raise ValueError("Invalid variant")
        sku,item,label=v["sku"],v["item"],v["label"]
        if not isinstance(sku,str) or not SKU.fullmatch(sku) or sku in seen or not isinstance(item,str) or item not in items or not isinstance(label,str) or not 1<=len(label.strip())<=100:
            raise ValueError("Invalid SKU, product or label")
        if type(v["price_minor"]) is not int or not 0<=v["price_minor"]<=100000000 or type(v["stock"]) is not int or not 0<=v["stock"]<=1000000:
            raise ValueError("Invalid variant price or stock")
        seen.add(sku)
    return config
def money(amount,currency):
    return currency+" "+str(amount//100)+"."+str(amount%100).zfill(2)
def render(config):
    rows=[]
    for v in config["variants"]:
        label=escape(v["item"]+" — "+v["label"]+" — "+money(v["price_minor"],config["currency"]))
        rows.append('<label>'+label+' <input name="qty-'+v["sku"]+'" type="number" min="0" max="100" value="0" required></label>')
    return '<section><h2>Request a cart order</h2><p><a href="/account">Sign in or create a local account</a> to track new orders, or continue as a guest.</p><form action="/cart" method="post"><label>Name <input name="name" maxlength="100" required></label><label>Contact email <input name="email" type="email" maxlength="254" required></label><p>Contact details are stored locally for order administration. No marketing opt-in or payment is collected.</p>'+"".join(rows)+'<button>Submit cart request</button></form><p>Prices are estimates for the requested items. No payment, shipping, tax or confirmed order. Stock is allocated only after operator acceptance.</p></section>'
def schema(conn,config):
    conn.execute("CREATE TABLE IF NOT EXISTS cart_stock(sku TEXT PRIMARY KEY,quantity INTEGER NOT NULL CHECK(quantity>=0))")
    conn.execute("CREATE TABLE IF NOT EXISTS cart_stock_event(id INTEGER PRIMARY KEY,sku TEXT NOT NULL,previous INTEGER NOT NULL,current INTEGER NOT NULL,reason TEXT NOT NULL,order_id INTEGER,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS cart_customer(id INTEGER PRIMARY KEY,email TEXT NOT NULL UNIQUE,name TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS cart_order(id INTEGER PRIMARY KEY,customer_id INTEGER NOT NULL REFERENCES cart_customer(id),name TEXT NOT NULL,email TEXT NOT NULL,currency TEXT NOT NULL,lines TEXT NOT NULL,total_minor INTEGER NOT NULL,status TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE INDEX IF NOT EXISTS cart_order_status_id ON cart_order(status,id DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS cart_order_customer_id ON cart_order(customer_id)")
    conn.execute("CREATE TABLE IF NOT EXISTS cart_event(id INTEGER PRIMARY KEY,order_id INTEGER NOT NULL,previous TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS cart_contact_profile(customer_id INTEGER PRIMARY KEY REFERENCES cart_customer(id),label TEXT NOT NULL DEFAULT 'new',note TEXT NOT NULL DEFAULT '',revision INTEGER NOT NULL DEFAULT 1)")
    conn.execute("CREATE TABLE IF NOT EXISTS cart_contact_event(id INTEGER PRIMARY KEY,customer_id INTEGER NOT NULL,previous TEXT NOT NULL,current TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    columns={r[1] for r in conn.execute("PRAGMA table_info(cart_order)")}
    if "account_id" not in columns:
        conn.execute("ALTER TABLE cart_order ADD COLUMN account_id INTEGER")
    conn.execute("CREATE INDEX IF NOT EXISTS cart_order_account_id ON cart_order(account_id,id DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS cart_event_order_id ON cart_event(order_id,id)")
    conn.execute("CREATE INDEX IF NOT EXISTS cart_contact_event_customer_id ON cart_contact_event(customer_id,id)")
    for v in config["variants"]:
        conn.execute("INSERT OR IGNORE INTO cart_stock VALUES (?,?)",(v["sku"],v["stock"]))
def submit(db,config,fields,account_id=None):
    fields=dict(fields)
    name=fields.pop("name","").strip()
    email=fields.pop("email","").strip().lower()
    if not 1<=len(name)<=100 or not 1<=len(email)<=254 or not EMAIL.fullmatch(email):
        raise ValueError("Valid contact required")
    by_key={"qty-"+v["sku"]:v for v in config["variants"]}
    if set(fields)-set(by_key):
        raise ValueError("Unknown variant")
    lines=[]
    for key,raw in fields.items():
        if not isinstance(raw,str) or not re.fullmatch(r"[0-9]{1,3}",raw) or not 0<=int(raw)<=100:
            raise ValueError("Invalid cart quantity")
        qty=int(raw)
        if qty:
            v=by_key[key]
            lines.append({k:v[k] for k in ("sku","item","label","price_minor")}|{"quantity":qty})
    if not lines:
        raise ValueError("Choose at least one item")
    total=sum(v["price_minor"]*v["quantity"] for v in lines)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        conn.execute("INSERT OR IGNORE INTO cart_customer(email,name) VALUES (?,?)",(email,name))
        customer=conn.execute("SELECT id FROM cart_customer WHERE email=?",(email,)).fetchone()[0]
        if account_id is not None and not conn.execute("SELECT 1 FROM customer_account WHERE id=?",(account_id,)).fetchone():
            raise ValueError("Account unavailable")
        rid=conn.execute("INSERT INTO cart_order(customer_id,name,email,currency,lines,total_minor,status,account_id) VALUES (?,?,?,?,?,?,'pending',?)",(customer,name,email,config["currency"],json.dumps(lines,ensure_ascii=False),total,account_id)).lastrowid
        return {"id":rid,"total_minor":total,"currency":config["currency"]}
def orders(db,config):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        return [dict(id=i,customer_id=c,name=n,email=e,currency=u,lines=json.loads(l),total_minor=t,status=s,created_at=d) for i,c,n,e,u,l,t,s,d in conn.execute("SELECT id,customer_id,name,email,currency,lines,total_minor,status,created_at FROM cart_order ORDER BY id DESC")]
def order_page(db,config,status="all",limit=50,offset=0):
    """Return one bounded operator page and consistent status counts."""
    if status not in ("all","pending","accepted","declined","cancelled","fulfilled") or type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=5000000:
        raise ValueError("Invalid cart page")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        counts={key:count for key,count in conn.execute("SELECT status,count(*) FROM cart_order GROUP BY status")}
        query="SELECT id,customer_id,name,email,currency,lines,total_minor,status,created_at FROM cart_order"
        params=()
        if status!="all":
            query+=" WHERE status=?"
            params=(status,)
        query+=" ORDER BY id DESC LIMIT ? OFFSET ?"
        rows=[dict(id=i,customer_id=c,name=n,email=e,currency=u,lines=json.loads(l),total_minor=t,status=s,created_at=d) for i,c,n,e,u,l,t,s,d in conn.execute(query,(*params,limit,offset))]
        return {"rows":rows,"counts":counts,"total":sum(counts.values()) if status=="all" else counts.get(status,0)}
def contact_orders(db,config,contact_id,status="all",limit=50,offset=0):
    """Operator-only caller; local contact grouping is not verified account identity."""
    if type(contact_id) is not int or not 1<=contact_id<=2**63-1 or status not in ("all","pending","accepted","declined","cancelled","fulfilled") or type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=5000000:
        raise ValueError("Invalid contact history filter")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        contact=conn.execute("SELECT c.name,c.email,COALESCE(p.label,'new') FROM cart_customer c LEFT JOIN cart_contact_profile p ON p.customer_id=c.id WHERE c.id=?",(contact_id,)).fetchone()
        if not contact:
            raise LookupError("Contact unavailable")
        counts=dict(conn.execute("SELECT status,count(*) FROM cart_order WHERE customer_id=? GROUP BY status",(contact_id,)))
        predicate="customer_id=? AND (?='all' OR status=?)"
        rows=[dict(id=i,currency=u,lines=json.loads(l),total_minor=t,status=s,created_at=d) for i,u,l,t,s,d in conn.execute("SELECT id,currency,lines,total_minor,status,created_at FROM cart_order WHERE "+predicate+" ORDER BY id DESC LIMIT ? OFFSET ?",(contact_id,status,status,limit,offset))]
        return {"contact":{"id":contact_id,"name":contact[0],"email":contact[1],"label":contact[2]},"counts":counts,"rows":rows,"total":sum(counts.values()) if status=="all" else counts.get(status,0)}

CONTACT_LABELS=("new","active","follow-up","closed")
def customers(db,config):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        return [dict(id=i,email=e,name=n,requests=count,label=label,note=note,revision=revision) for i,e,n,count,label,note,revision in conn.execute("SELECT c.id,c.email,c.name,count(o.id),COALESCE(p.label,'new'),COALESCE(p.note,''),COALESCE(p.revision,0) FROM cart_customer c LEFT JOIN cart_order o ON o.customer_id=c.id LEFT JOIN cart_contact_profile p ON p.customer_id=c.id GROUP BY c.id ORDER BY c.id")]
def contact_page(db,config,limit=50,offset=0,label="all",search=""):
    """Bounded contacts with optional operational label and per-contact counts."""
    if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=5000000 or not isinstance(label,str) or label not in ("all",*CONTACT_LABELS):
        raise ValueError("Invalid contact page")
    if not isinstance(search,str) or len(search)>254 or any(ord(ch)<32 or ord(ch)==127 for ch in search):
        raise ValueError("Invalid contact search")
    search=search.strip()
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        predicate="(?='all' OR COALESCE(p.label,'new')=?)"
        params=(label,label)
        if search:
            # Canonically equivalent Unicode text and casefolded literal substring.
            # This is for discovery only; never change identity or stored spelling.
            def folded(value):
                return unicodedata.normalize("NFC",unicodedata.normalize("NFC",value).casefold())
            conn.create_function("forge_contact_fold",1,folded,deterministic=True)
            predicate+=" AND (instr(forge_contact_fold(c.name),?)>0 OR instr(forge_contact_fold(c.email),?)>0)"
            query=folded(search)
            params=(*params,query,query)
        total=conn.execute("SELECT count(*) FROM cart_customer c LEFT JOIN cart_contact_profile p ON p.customer_id=c.id WHERE "+predicate,params).fetchone()[0]
        rows=[dict(id=i,email=e,name=n,requests=count,label=tag,note=note,revision=revision) for i,e,n,count,tag,note,revision in conn.execute("""
          SELECT c.id,c.email,c.name,
                 (SELECT count(*) FROM cart_order o WHERE o.customer_id=c.id),
                 COALESCE(p.label,'new'),COALESCE(p.note,''),COALESCE(p.revision,0)
          FROM cart_customer c LEFT JOIN cart_contact_profile p ON p.customer_id=c.id
          WHERE """+predicate+" ORDER BY c.id LIMIT ? OFFSET ?",(*params,limit,offset))]
        return {"rows":rows,"total":total}

def update_contact(db,config,customer_id,revision,label,note):
    if type(customer_id) is not int or type(revision) is not int or label not in CONTACT_LABELS or not isinstance(note,str) or len(note)>1000:
        raise ValueError("Invalid contact update")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        if not conn.execute("SELECT 1 FROM cart_customer WHERE id=?",(customer_id,)).fetchone():
            raise ValueError("Unknown contact")
        previous=conn.execute("SELECT label,note,revision FROM cart_contact_profile WHERE customer_id=?",(customer_id,)).fetchone() or ("new","",0)
        if previous[2]!=revision:
            raise ValueError("Contact changed; reload before editing")
        conn.execute("INSERT INTO cart_contact_profile VALUES (?,?,?,?) ON CONFLICT(customer_id) DO UPDATE SET label=excluded.label,note=excluded.note,revision=excluded.revision",(customer_id,label,note,revision+1))
        conn.execute("INSERT INTO cart_contact_event(customer_id,previous,current) VALUES (?,?,?)",(customer_id,json.dumps(dict(label=previous[0],note_changed=previous[1]!=note)),json.dumps(dict(label=label,note_changed=previous[1]!=note))))
        return revision+1

def clear_contact_notes(db,config,customer_id,revision):
    """Explicit operator cleanup of free-text notes only; retain contact and order history."""
    if type(customer_id) is not int or type(revision) is not int or revision<0:
        raise ValueError("Invalid contact identity")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        if not conn.execute("SELECT 1 FROM cart_customer WHERE id=?",(customer_id,)).fetchone():
            raise ValueError("Unknown contact")
        previous=conn.execute("SELECT label,note,revision FROM cart_contact_profile WHERE customer_id=?",(customer_id,)).fetchone() or ("new","",0)
        if previous[2]!=revision:
            raise ValueError("Contact changed; reload before editing")
        # Older versions copied free-text into audit events. Strip that field
        # without changing event identity, label transitions or timestamps.
        for event_id,raw_before,raw_after in conn.execute("SELECT id,previous,current FROM cart_contact_event WHERE customer_id=?",(customer_id,)):
            before,after=json.loads(raw_before),json.loads(raw_after)
            if "note" in before or "note" in after:
                changed=before.get("note","")!=after.get("note","")
                before.pop("note",None);after.pop("note",None)
                before["note_changed"]=after["note_changed"]=changed
                conn.execute("UPDATE cart_contact_event SET previous=?,current=? WHERE id=?",(json.dumps(before),json.dumps(after),event_id))
        conn.execute("INSERT INTO cart_contact_profile VALUES (?,?,?,?) ON CONFLICT(customer_id) DO UPDATE SET note='',revision=excluded.revision",(customer_id,previous[0],"",revision+1))
        conn.execute("INSERT INTO cart_contact_event(customer_id,previous,current) VALUES (?,?,?)",(customer_id,json.dumps(dict(label=previous[0])),json.dumps(dict(label=previous[0],notes_cleared=True))))
        return revision+1

RETENTION_WINDOWS=(30,90,180,365,730)
def retention_review(db,days=365):
    """Read-only review of closed carts; no authorization to erase records."""
    if type(days) is not int or days not in RETENTION_WINDOWS:
        raise ValueError("Invalid review window")
    result={"days":days,"older":0,"account_linked":0,"unlinked":0,"unknown_closure":0,"active":0,"sample":[]}
    path=Path(db).resolve()
    if not path.is_file():
        return result
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as conn, conn:
        conn.execute("BEGIN")
        tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "cart_order" not in tables:
            return result
        columns={r[1] for r in conn.execute("PRAGMA table_info(cart_order)")}
        account="o.account_id" if "account_id" in columns else "NULL"
        result["active"]=conn.execute("SELECT count(*) FROM cart_order WHERE status IN ('pending','accepted')").fetchone()[0]
        if "cart_event" not in tables:
            result["unknown_closure"]=conn.execute("SELECT count(*) FROM cart_order WHERE status IN ('fulfilled','cancelled','declined')").fetchone()[0]
            return result
        # Missing, mismatched or malformed terminal events are excluded.
        query="""WITH closed AS (
            SELECT o.id,o.status,"""+account+""" AS account_id,
                   CASE WHEN e.status=o.status AND datetime(e.created_at)<=datetime('now')
                        THEN datetime(e.created_at) END AS closed_at
            FROM cart_order o LEFT JOIN cart_event e ON e.id=(
                SELECT id FROM cart_event WHERE order_id=o.id ORDER BY id DESC LIMIT 1
            ) WHERE o.status IN ('fulfilled','cancelled','declined')
        ) """
        cutoff="-"+str(days)+" days"
        older,linked,unknown=conn.execute(query+"""
            SELECT coalesce(sum(closed_at<=datetime('now',?)),0),
                   coalesce(sum(closed_at<=datetime('now',?) AND account_id IS NOT NULL),0),
                   coalesce(sum(closed_at IS NULL),0) FROM closed
        """,(cutoff,cutoff)).fetchone()
        result.update(older=older,account_linked=linked,unlinked=older-linked,unknown_closure=unknown)
        result["sample"]=[dict(id=i,status=s,closed_at=t,account_linked=bool(a)) for i,s,t,a in conn.execute(query+"""
            SELECT id,status,closed_at,account_id IS NOT NULL FROM closed
            WHERE closed_at<=datetime('now',?) ORDER BY closed_at,id LIMIT 25
        """,(cutoff,))]
        return result

def stock(db,config,sku=None,quantity=None):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        allowed={v["sku"] for v in config["variants"]}
        if sku is not None:
            if sku not in allowed or type(quantity) is not int or not 0<=quantity<=1000000:
                raise ValueError("Invalid variant inventory")
            previous=conn.execute("SELECT quantity FROM cart_stock WHERE sku=?",(sku,)).fetchone()[0]
            if previous!=quantity:
                conn.execute("UPDATE cart_stock SET quantity=? WHERE sku=?",(quantity,sku))
                conn.execute("INSERT INTO cart_stock_event(sku,previous,current,reason) VALUES (?,?,?,'manual')",(sku,previous,quantity))
        return {k:v for k,v in conn.execute("SELECT sku,quantity FROM cart_stock ORDER BY sku") if k in allowed}
def transition(db,config,order,status):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        row=conn.execute("SELECT status,lines FROM cart_order WHERE id=?",(order,)).fetchone()
        if not row or status not in TRANSITIONS.get(row[0],set()):
            raise ValueError("Invalid order transition")
        previous,raw=row
        lines=json.loads(raw)
        if status=="accepted":
            allowed={v["sku"] for v in config["variants"]}
            for line in lines:
                if line["sku"] not in allowed or conn.execute("UPDATE cart_stock SET quantity=quantity-? WHERE sku=? AND quantity>=?",(line["quantity"],line["sku"],line["quantity"])).rowcount!=1:
                    raise ValueError("Insufficient variant stock; no allocation applied")
                current=conn.execute("SELECT quantity FROM cart_stock WHERE sku=?",(line["sku"],)).fetchone()[0]
                conn.execute("INSERT INTO cart_stock_event(sku,previous,current,reason,order_id) VALUES (?,?,?,'allocated',?)",(line["sku"],current+line["quantity"],current,order))
        elif status=="cancelled" and previous=="accepted":
            for line in lines:
                if conn.execute("UPDATE cart_stock SET quantity=quantity+? WHERE sku=?",(line["quantity"],line["sku"])).rowcount!=1:
                    raise ValueError("Missing original stock allocation")
                current=conn.execute("SELECT quantity FROM cart_stock WHERE sku=?",(line["sku"],)).fetchone()[0]
                conn.execute("INSERT INTO cart_stock_event(sku,previous,current,reason,order_id) VALUES (?,?,?,'released',?)",(line["sku"],current-line["quantity"],current,order))
        conn.execute("UPDATE cart_order SET status=? WHERE id=?",(status,order))
        conn.execute("INSERT INTO cart_event(order_id,previous,status) VALUES (?,?,?)",(order,previous,status))
def history(db,config,order):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        return [dict(previous=p,status=s,created_at=t) for p,s,t in conn.execute("SELECT previous,status,created_at FROM cart_event WHERE order_id=? ORDER BY id",(order,))]

def cancel_pending_owned(db,account_id,order_id):
    """Owner may cancel only a pending request; never release accepted stock here."""
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cart_order'").fetchone():
            raise ValueError("Order unavailable")
        if "account_id" not in {r[1] for r in conn.execute("PRAGMA table_info(cart_order)")}:
            raise ValueError("Order unavailable")
        if conn.execute("UPDATE cart_order SET status='cancelled' WHERE id=? AND account_id=? AND status='pending'",(order_id,account_id)).rowcount!=1:
            raise ValueError("Order unavailable")
        conn.execute("INSERT INTO cart_event(order_id,previous,status) VALUES (?,'pending','cancelled')",(order_id,))

def stock_history(db,config,sku,limit=20):
    if sku not in {v["sku"] for v in config["variants"]} or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid stock history request")
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        schema(conn,config)
        return [dict(previous=p,current=c,reason=r,order_id=o,created_at=t) for p,c,r,o,t in conn.execute("SELECT previous,current,reason,order_id,created_at FROM cart_stock_event WHERE sku=? ORDER BY id DESC LIMIT ?",(sku,limit))]
