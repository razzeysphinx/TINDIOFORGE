"""Configurable first-party UI components; text-only data, never arbitrary HTML."""
from html import escape
COMPONENTS={
 "feature-grid":("Feature grid","Describe genuine products, benefits or service features","ul"),
 "process-steps":("Process steps","Explain the real customer journey in order","ol"),
 "price-list":("Price list","Publish user-supplied prices or quotations","dl"),
 "contact-details":("Contact details","Display user-provided address, hours or contact information","dl"),
}
def catalog():
    return [dict(id=k,name=v[0],description=v[1],properties=["title","rows"],source="Forge first-party",framework="HTML/CSS",dependencies=[],version=1) for k,v in COMPONENTS.items()]

def normalize(block):
    if not isinstance(block,dict) or set(block)!={"component","title","rows"} or not isinstance(block["component"],str) or block["component"] not in COMPONENTS:
        raise ValueError("Unknown component")
    title=block["title"]
    rows=block["rows"]
    if not isinstance(title,str) or not 1<=len(title.strip())<=120 or not isinstance(rows,list) or not 1<=len(rows)<=12:
        raise ValueError("Invalid component content")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"label","value"} or any(not isinstance(row[k],str) or not 1<=len(row[k].strip())<=limit for k,limit in (("label",160),("value",500))):
            raise ValueError("Invalid component row")
    return dict(component=block["component"],title=title.strip(),rows=[dict(label=r["label"].strip(),value=r["value"].strip()) for r in rows])

def render(block):
    block=normalize(block)
    kind=COMPONENTS[block["component"]][2]
    if kind=="dl":
        body="<dl>"+"".join("<div><dt>"+escape(r["label"])+"</dt><dd>"+escape(r["value"])+"</dd></div>" for r in block["rows"])+"</dl>"
    else:
        body="<"+kind+">"+"".join("<li><h3>"+escape(r["label"])+"</h3><p>"+escape(r["value"])+"</p></li>" for r in block["rows"])+"</"+kind+">"
    return '<section class="forge-component forge-component-'+block["component"]+'"><h2>'+escape(block["title"])+"</h2>"+body+"</section>"

CSS=".forge-component h3{margin:0 0 .5rem}.forge-component dl{margin:0}.forge-component dl div{border-bottom:1px solid #bbb;padding:var(--forge-spacing,1rem) 0}.forge-component dt{font-weight:700}.forge-component dd{margin:.35rem 0 0;overflow-wrap:anywhere}.forge-component ol{padding-left:1.6rem}.forge-component li{overflow-wrap:anywhere}"

def assemble(blocks=None):
    if blocks is None:
        blocks=[]
    if not isinstance(blocks,list) or len(blocks)>5:
        raise ValueError("Maximum five reusable components")
    validated=[normalize(b) for b in blocks]
    return "".join(render(b) for b in validated),CSS if validated else "",validated

def preview(block):
    return {"html":'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><style>body{font:16px system-ui;padding:1rem;color:#17212b}'+CSS+'</style><main>'+render(block)+'</main></html>',"config":normalize(block)}
