"""First-party templates and reusable sections; no third-party code or invented business facts."""
from html import escape
TEMPLATES={
 "grid":dict(name="Catalog grid",description="Responsive grid for products, menus and services",css=""),
 "editorial":dict(name="Editorial list",description="Single-column text-first layout",css="main ul{display:block}main li{margin-bottom:var(--forge-spacing);border-width:0 0 1px;padding-inline:0}header{max-width:48rem}"),
 "compact":dict(name="Compact catalog",description="Dense two-column catalog where space permits",css="main ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,10rem),1fr))}header,main{padding:clamp(1rem,3vw,2rem)}"),
}
SECTIONS=["catalog","information","request","faq","about"]
DEFAULT_SECTIONS=SECTIONS[:3]
def template(name):
    if not isinstance(name,str) or name not in TEMPLATES:
        raise ValueError("Unknown template")
    return TEMPLATES[name]
def section_content(content=None):
    if content is None:
        content={}
    if not isinstance(content,dict) or set(content)-{"information","about","faq"}:
        raise ValueError("Invalid section content")
    result={"information":"","about":"","faq":[]}
    for key in ("information","about"):
        value=content.get(key,"")
        if not isinstance(value,str) or len(value)>2000:
            raise ValueError("Invalid section text")
        result[key]=value
    rows=content.get("faq",[])
    if not isinstance(rows,list) or len(rows)>12:
        raise ValueError("Invalid FAQ")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"question","answer"}:
            raise ValueError("Invalid FAQ item")
        if any(not isinstance(row[k],str) or not 1<=len(row[k].strip())<=limit for k,limit in (("question",200),("answer",1000))):
            raise ValueError("Invalid FAQ text")
        result["faq"].append(dict(row))
    return result
def extra_sections(content):
    return {"about":'<section><h2>About us</h2><p>'+escape(content["about"])+'</p></section>' if content["about"] else "",
            "faq":'<section><h2>Frequently asked questions</h2>'+"".join('<details><summary>'+escape(row["question"])+'</summary><p>'+escape(row["answer"])+'</p></details>' for row in content["faq"])+'</section>' if content["faq"] else ""}
def catalog():
    return [dict(id=k,name=v["name"],description=v["description"],source="Forge first-party") for k,v in TEMPLATES.items()]
