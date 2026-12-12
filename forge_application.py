"""Versioned, declarative application module. No user-authored executable code."""
import re
from html import escape

def normalize(config,items):
    if config is None:
        return None
    if not isinstance(config,dict) or set(config)!={"version","kind","title","currency","max_quantity","rates","addon"} or type(config["version"]) is not int or config["version"]!=1 or config["kind"]!="quantity-estimate":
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
    addon=config["addon"]
    if addon is not None:
        if not isinstance(addon,dict) or set(addon)!={"label","price_minor"} or not isinstance(addon["label"],str) or not 1<=len(addon["label"].strip())<=100 or type(addon["price_minor"]) is not int or not 0<=addon["price_minor"]<=100000000:
            raise ValueError("Invalid application add-on")
        addon=dict(label=addon["label"].strip(),price_minor=addon["price_minor"])
    return dict(version=1,kind="quantity-estimate",title=title.strip(),currency=config["currency"],max_quantity=config["max_quantity"],rates=result,addon=addon)

def calculate(config,values):
    if config is None or not isinstance(values,dict) or not {"item","quantity"}<=set(values)<= {"item","quantity","addon"}:
        raise ValueError("Invalid estimate input")
    item=values["item"]
    quantity=values["quantity"]
    if not isinstance(quantity,str) or not re.fullmatch(r"[1-9][0-9]{0,2}",quantity) or int(quantity)>config["max_quantity"]:
        raise ValueError("Invalid quantity")
    quantity=int(quantity)
    rate=next((r for r in config["rates"] if r["item"]==item),None)
    if rate is None or ("addon" in values and (values["addon"]!="yes" or config["addon"] is None)):
        raise ValueError("Unknown estimate option")
    extra=config["addon"]["price_minor"] if "addon" in values else 0
    subtotal=quantity*rate["price_minor"]
    return dict(item=item,quantity=quantity,unit_minor=rate["price_minor"],subtotal_minor=subtotal,addon_minor=extra,total_minor=subtotal+extra,currency=config["currency"])

def money(amount,currency):
    return currency+" "+str(amount//100)+"."+str(amount%100).zfill(2)

def render(config):
    options="".join('<option value="'+escape(r["item"],quote=True)+'">'+escape(r["item"])+'</option>' for r in config["rates"])
    addon='<label><input type="checkbox" name="addon" value="yes"> '+escape(config["addon"]["label"])+'</label>' if config["addon"] else ""
    return '<section aria-label="Estimate application"><h2>'+escape(config["title"])+'</h2><form action="/estimate" method="post"><label>Estimate item <select name="item" aria-label="Estimate item" required>'+options+'</select></label><label>Estimate quantity <input type="number" name="quantity" min="1" max="'+str(config["max_quantity"])+'" value="1" required></label>'+addon+'<button type="submit">Calculate estimate</button></form><p>Estimate only. No order, booking, payment or stock reservation is created.</p></section>'

def result_page(result):
    total=money(result["total_minor"],result["currency"])
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Estimate result</title><link rel="stylesheet" href="/style.css"></head><body><main><h1>Estimate result</h1><p>'+escape(result["item"])+' × '+str(result["quantity"])+'</p><p>Items subtotal: '+money(result["subtotal_minor"],result["currency"])+'</p><p>Add-on: '+money(result["addon_minor"],result["currency"])+'</p><p>Estimated total: '+total+'</p><p>Estimate only. No order or payment created.</p><a href="/">Return to website</a></main></body></html>'
