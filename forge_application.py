"""Versioned, declarative application module. No user-authored executable code."""
import re,json
from html import escape

def normalize_addon(addon,items,max_quantity):
    if not isinstance(addon,dict) or not {"label","price_minor"}<=set(addon)<={"label","price_minor","minimum_quantity","eligible_items","billing"} or not isinstance(addon["label"],str) or not 1<=len(addon["label"].strip())<=100 or type(addon["price_minor"]) is not int or not 0<=addon["price_minor"]<=100000000:
        raise ValueError("Invalid application add-on")
    minimum=addon.get("minimum_quantity",1)
    eligible=addon.get("eligible_items",items)
    if type(minimum) is not int or not 1<=minimum<=max_quantity or not isinstance(eligible,list) or not 1<=len(eligible)<=20 or any(not isinstance(i,str) or i not in items for i in eligible) or len(set(eligible))!=len(eligible):
        raise ValueError("Invalid add-on condition")
    billing=addon.get("billing","fixed")
    if billing not in ("fixed","per-unit"):
        raise ValueError("Invalid add-on billing")
    return dict(label=addon["label"].strip(),price_minor=addon["price_minor"],minimum_quantity=minimum,eligible_items=list(eligible),billing=billing)
def normalize(config,items):
    if config is None:
        return None
    if not isinstance(items,list) or len(items)>100 or any(not isinstance(item,str) or not 1<=len(item.strip())<=200 for item in items):
        raise ValueError("Invalid application catalog")
    required={"version","kind","title","currency","max_quantity","rates","addon"}
    if not isinstance(config,dict) or not required<=set(config)<=required|{"tiers","extra_addons"} or type(config["version"]) is not int or config["version"]!=1 or config["kind"]!="quantity-estimate":
        raise ValueError("Invalid application configuration")
    title=config["title"]
    if not isinstance(title,str) or not 1<=len(title.strip())<=100 or config["currency"] not in ("PHP","USD","EUR") or type(config["max_quantity"]) is not int or not 1<=config["max_quantity"]<=100:
        raise ValueError("Invalid application settings")
    rates=config["rates"]
    if not isinstance(rates,list) or not 1<=len(rates)<=20:
        raise ValueError("Choose 1–20 priced catalog items")
    seen=set()
    result=[]
    for row in rates:
        if not isinstance(row,dict) or set(row)!={"item","price_minor"} or not isinstance(row["item"],str) or row["item"] not in items or row["item"] in seen or type(row["price_minor"]) is not int or not 0<=row["price_minor"]<=100000000:
            raise ValueError("Invalid application rate")
        seen.add(row["item"])
        result.append(dict(row))
    priced=[r["item"] for r in result]
    addon=normalize_addon(config["addon"],priced,config["max_quantity"]) if config["addon"] is not None else None
    extras=config.get("extra_addons",[])
    if not isinstance(extras,list) or len(extras)>3:
        raise ValueError("Choose at most three additional add-ons")
    ids=set()
    checked_extras=[]
    for extra in extras:
        if not isinstance(extra,dict) or "id" not in extra or not isinstance(extra["id"],str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}",extra["id"]) or extra["id"] in ids:
            raise ValueError("Invalid or duplicate add-on id")
        ids.add(extra["id"])
        rule=normalize_addon({k:v for k,v in extra.items() if k!="id"},priced,config["max_quantity"])
        checked_extras.append(dict(id=extra["id"],**rule))
    tiers=config.get("tiers",[])
    if not isinstance(tiers,list) or len(tiers)>60:
        raise ValueError("Invalid quantity tiers")
    thresholds=set()
    counts={}
    checked=[]
    for tier in tiers:
        if not isinstance(tier,dict) or set(tier)!={"item","minimum_quantity","price_minor"} or not isinstance(tier["item"],str) or tier["item"] not in seen or type(tier["minimum_quantity"]) is not int or not 2<=tier["minimum_quantity"]<=config["max_quantity"] or type(tier["price_minor"]) is not int or not 0<=tier["price_minor"]<=100000000:
            raise ValueError("Invalid quantity tier")
        key=(tier["item"],tier["minimum_quantity"])
        counts[key[0]]=counts.get(key[0],0)+1
        if key in thresholds or counts[key[0]]>5:
            raise ValueError("Duplicate tier or more than five tiers per item")
        thresholds.add(key)
        checked.append(dict(tier))
    normalized=dict(version=1,kind="quantity-estimate",title=title.strip(),currency=config["currency"],max_quantity=config["max_quantity"],rates=result,addon=addon)
    if checked_extras:
        normalized["extra_addons"]=checked_extras
    if checked:
        order={row["item"]:i for i,row in enumerate(result)}
        normalized["tiers"]=sorted(checked,key=lambda row:(order[row["item"]],row["minimum_quantity"]))
    return normalized

def calculate(config,values):
    if config is None or not isinstance(values,dict):
        raise ValueError("Invalid estimate input")
    rules={}
    if config["addon"] is not None:
        rules["addon"]=config["addon"]
    rules.update(("addon-"+rule["id"],rule) for rule in config.get("extra_addons",[]))
    if not {"item","quantity"}<=set(values)<= {"item","quantity"}|set(rules):
        raise ValueError("Invalid estimate input")
    item=values["item"]
    quantity=values["quantity"]
    if not isinstance(quantity,str) or not re.fullmatch(r"[1-9][0-9]{0,2}",quantity) or int(quantity)>config["max_quantity"]:
        raise ValueError("Invalid quantity")
    quantity=int(quantity)
    rate=next((r for r in config["rates"] if r["item"]==item),None)
    if rate is None:
        raise ValueError("Unknown estimate option")
    lines=[]
    for key,rule in rules.items():
        if key not in values:
            continue
        if values[key]!="yes" or quantity<rule["minimum_quantity"] or item not in rule["eligible_items"]:
            raise ValueError("Add-on condition not satisfied")
        amount=rule["price_minor"]*(quantity if rule.get("billing","fixed")=="per-unit" else 1)
        lines.append(dict(id=key,label=rule["label"],amount_minor=amount))
    extra=sum(line["amount_minor"] for line in lines)
    applicable=[tier for tier in config.get("tiers",[]) if tier["item"]==item and tier["minimum_quantity"]<=quantity]
    unit=max(applicable,key=lambda tier:tier["minimum_quantity"])["price_minor"] if applicable else rate["price_minor"]
    subtotal=quantity*unit
    result=dict(item=item,quantity=quantity,unit_minor=unit,subtotal_minor=subtotal,addon_minor=extra,total_minor=subtotal+extra,currency=config["currency"])
    if config.get("extra_addons"):
        result["addon_lines"]=lines
    return result

def normalize_scenarios(cases):
    if not isinstance(cases,list) or not 1<=len(cases)<=30:
        raise ValueError("Provide one to thirty estimate test cases")
    checked=[]
    for case in cases:
        if not isinstance(case,dict) or set(case)!={"name","values","expected_total_minor"}:
            raise ValueError("Invalid scenario")
        name,values,expected=case["name"],case["values"],case["expected_total_minor"]
        if not isinstance(name,str) or not 1<=len(name.strip())<=100 or not isinstance(values,dict) or len(values)>6 or any(not isinstance(k,str) or len(k)>64 or not isinstance(v,str) or len(v)>200 for k,v in values.items()) or (expected is not None and (type(expected) is not int or not 0<=expected<=50000000000)):
            raise ValueError("Invalid scenario fields")
        checked.append(dict(name=name.strip(),values=dict(values),expected_total_minor=expected))
    if len({case["name"] for case in checked})!=len(checked):
        raise ValueError("Duplicate scenario names")
    return checked

def scenario_report(config,cases):
    """Compare authoritative calculations against explicitly authored expectations."""
    if config is None:
        raise ValueError("Enable estimate application first")
    rows=[]
    for case in normalize_scenarios(cases):
        name,values,expected=case["name"],case["values"],case["expected_total_minor"]
        try:
            result=calculate(config,values)
        except ValueError:
            actual=None
        else:
            actual=result["total_minor"]
        rows.append(dict(name=name,expected_total_minor=expected,actual_total_minor=actual,passed=actual==expected))
    return {"currency":config["currency"],"passed":sum(row["passed"] for row in rows),"total":len(rows),"cases":rows,"scope":"User-authored expectations; no orders or payment created. Null expects the server to reject the input."}

def boundary_report(config):
    """Read-only scenario calculations around authored pricing/eligibility thresholds."""
    if config is None:
        raise ValueError("Enable estimate application first")
    rules=[]
    if config["addon"] is not None:
        rules.append(("addon",config["addon"]))
    rules.extend(("addon-"+rule["id"],rule) for rule in config.get("extra_addons",[]))
    cases=[]
    for rate in config["rates"]:
        item=rate["item"]
        max_quantity=config["max_quantity"]
        thresholds={1,max_quantity}
        for tier in config.get("tiers",[]):
            if tier["item"]==item:
                q=tier["minimum_quantity"]
                thresholds.update((q-1,q))
        for _,rule in rules:
            if item in rule["eligible_items"]:
                q=rule["minimum_quantity"]
                thresholds.update((max(1,q-1),q))
        for q in sorted(thresholds):
            values={"item":item,"quantity":str(q)}
            eligible=[key for key,rule in rules if item in rule["eligible_items"] and q>=rule["minimum_quantity"]]
            base=calculate(config,values)
            inclusive=calculate(config,dict(values,**{key:"yes" for key in eligible}))
            cases.append(dict(item=item,quantity=q,unit_minor=base["unit_minor"],base_minor=base["total_minor"],eligible_addons=eligible,all_eligible_minor=inclusive["total_minor"]))
    return {"currency":config["currency"],"cases":cases,"scope":"Boundary examples calculated from authored settings; not independent pricing verification or orders."}

def money(amount,currency):
    return currency+" "+str(amount//100)+"."+str(amount%100).zfill(2)

def render(config):
    options="".join('<option value="'+escape(r["item"],quote=True)+'">'+escape(r["item"])+' — '+money(r["price_minor"],config["currency"])+' / unit</option>' for r in config["rates"])
    tier_note=""
    if config.get("tiers"):
        rows="".join("<li>"+escape(tier["item"])+": "+str(tier["minimum_quantity"])+"+ units — "+money(tier["price_minor"],config["currency"])+" / unit</li>" for tier in config["tiers"])
        tier_note='<div><h3>Quantity pricing</h3><p>The highest qualifying quantity threshold sets the price for every unit of the selected item. Otherwise the listed base price applies.</p><ul>'+rows+'</ul></div>'
    addon=""
    rules=[("addon",config["addon"])] if config["addon"] else []
    rules.extend(("addon-"+rule["id"],rule) for rule in config.get("extra_addons",[]))
    for key,rule in rules:
        addon+='<div data-estimate-addon="true"><label><input type="checkbox" name="'+escape(key,quote=True)+'" value="yes"> '+escape(rule["label"])+'</label><p>Add-on price: '+money(rule["price_minor"],config["currency"])+(' per unit.' if rule.get("billing","fixed")=="per-unit" else ' per estimate.')+'</p><p>Available for '+escape(", ".join(rule["eligible_items"]))+' with quantity at least '+str(rule["minimum_quantity"])+'.</p></div>'
    return '<section aria-label="Estimate application"><h2>'+escape(config["title"])+'</h2><form action="/estimate" method="post"><label>Estimate item <select name="item" aria-label="Estimate item" required>'+options+'</select></label>'+tier_note+'<label>Estimate quantity <input type="number" name="quantity" min="1" max="'+str(config["max_quantity"])+'" value="1" required></label>'+addon+'<button type="submit">Calculate estimate</button></form><p>Estimate only. No order, booking, payment or stock reservation is created.</p></section>'

def result_page(result):
    total=money(result["total_minor"],result["currency"])
    lines=result.get("addon_lines",[])
    breakdown='<ul aria-label="Selected add-ons">'+"".join("<li>"+escape(line["label"])+": "+money(line["amount_minor"],result["currency"])+"</li>" for line in lines)+"</ul>" if lines else ""
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Estimate result</title><link rel="stylesheet" href="/style.css"></head><body><main><h1>Estimate result</h1><p>'+escape(result["item"])+' × '+str(result["quantity"])+'</p><p>Unit price: '+money(result["unit_minor"],result["currency"])+'</p><p>Items subtotal: '+money(result["subtotal_minor"],result["currency"])+'</p><p>Add-on: '+money(result["addon_minor"],result["currency"])+'</p>'+breakdown+'<p>Estimated total: '+total+'</p><p>Estimate only. No order or payment created.</p><a href="/">Return to website</a></main></body></html>'


class ScenarioSuites:
    """Private reusable authored expectations; never included in website exports."""
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS application_suite(
          id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,currency TEXT NOT NULL,cases TEXT NOT NULL,
          revision INTEGER NOT NULL DEFAULT 1,UNIQUE(owner,name))""")
    @staticmethod
    def valid_id(value):
        return type(value) is int and 1<=value<=2**53-1
    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,currency=c,revision=r) for i,n,c,r in self.db.execute("SELECT id,name,currency,revision FROM application_suite WHERE owner=? ORDER BY name,id",(owner,))]
    def read(self,token,suite_id):
        owner,_=self.service.auth.identity(token)
        if not self.valid_id(suite_id):
            raise ValueError("Invalid suite ID")
        row=self.db.execute("SELECT name,currency,cases,revision FROM application_suite WHERE owner=? AND id=?",(owner,suite_id)).fetchone()
        if not row:
            raise LookupError("Suite unavailable")
        return dict(id=suite_id,name=row[0],currency=row[1],cases=json.loads(row[2]),revision=row[3])
    def save(self,token,name,currency,cases,suite_id=None,revision=None):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80 or currency not in ("PHP","USD","EUR"):
            raise ValueError("Invalid suite settings")
        payload=json.dumps(normalize_scenarios(cases),ensure_ascii=False)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if suite_id is None:
                if revision is not None:
                    raise ValueError("Unexpected revision")
                if self.db.execute("SELECT count(*) FROM application_suite WHERE owner=?",(owner,)).fetchone()[0]>=50:
                    raise ValueError("Maximum 50 private suites")
                i=self.db.execute("INSERT INTO application_suite(owner,name,currency,cases) VALUES (?,?,?,?)",(owner,name.strip(),currency,payload)).lastrowid
                return dict(id=i,revision=1)
            if not self.valid_id(suite_id) or not self.valid_id(revision):
                raise ValueError("Invalid suite revision")
            result=self.db.execute("UPDATE application_suite SET name=?,currency=?,cases=?,revision=revision+1 WHERE owner=? AND id=? AND revision=?",(name.strip(),currency,payload,owner,suite_id,revision))
            if result.rowcount!=1:
                raise ValueError("Suite unavailable or revision conflict")
            return dict(id=suite_id,revision=revision+1)
    def remove(self,token,suite_id,revision):
        owner,_=self.service.auth.identity(token)
        if not self.valid_id(suite_id) or not self.valid_id(revision):
            raise ValueError("Invalid suite revision")
        with self.db:
            if self.db.execute("DELETE FROM application_suite WHERE owner=? AND id=? AND revision=?",(owner,suite_id,revision)).rowcount!=1:
                raise ValueError("Suite unavailable or revision conflict")
        return {"ok":True}
