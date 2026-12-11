"""Original, dependency-free static project generator."""
import argparse
import html
import io
import json
import re
import zipfile
from pathlib import Path

BLUEPRINTS = {
    "restaurant": ("Menu", "Opening hours", "#78350f"),
    "clinic": ("Services", "Appointment information", "#115e59"),
    "retail": ("Products", "Shopping information", "#3730a3"),
}

def generate(name, industry, description, items, accent=None):
    if industry not in BLUEPRINTS or not isinstance(name,str) or not 1<=len(name.strip())<=100:
        raise ValueError("Invalid business")
    if not isinstance(description,str) or len(description)>2000 or not isinstance(items,list) or len(items)>100:
        raise ValueError("Invalid content")
    section, info, default=BLUEPRINTS[industry]
    accent=accent or default
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",accent):
        raise ValueError("Invalid color")
    cards=[]
    for item in items:
        if not isinstance(item,str) or not 1<=len(item.strip())<=200:
            raise ValueError("Invalid item")
        cards.append("<li>"+html.escape(item)+"</li>")
    title=html.escape(name)
    options="".join("<option>"+html.escape(item)+"</option>" for item in items)
    form='<section><h2>Send a request</h2><form action="/request" method="post"><label>Name <input name="name" required maxlength="100"></label><label>Item <select name="item" required>'+options+'</select></label><button>Submit request</button></form><p>Requests require manual confirmation.</p></section>' if items else ""
    page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><link rel="stylesheet" href="style.css"></head><body><header><h1>{title}</h1><p>{html.escape(description)}</p></header><main><section><h2>{section}</h2><ul>{"".join(cards)}</ul></section><section><h2>{info}</h2><p>Contact the business directly for current availability.</p></section>{form}</main></body></html>"""
    css=f"body{{margin:0;font:1rem/1.6 system-ui;color:#17212b;background:#fff}}header,main{{padding:clamp(1rem,5vw,4rem);max-width:70rem;margin:auto}}header{{border-top:8px solid {accent}}}ul{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:1rem;padding:0;list-style:none}}li{{border:1px solid #bbb;padding:1rem;overflow-wrap:anywhere}}"
    return {"index.html":page,"server.py":Path(__file__).with_name("export_request_server.py").read_text(encoding="utf-8"),"style.css":css,"DESIGN.md":f"# Original design\nIndustry: {industry}\nAccent: {accent}\nSystem typography; responsive grid; semantic headings.\n","project.json":json.dumps(dict(name=name,industry=industry,description=description,items=items,accent=accent),ensure_ascii=False,indent=2),"README.md":"# Local website\nRun python server.py in this directory.\nLocal request intake persists in requests.db; manual confirmation required. No payments or confirmed bookings.\n"}

def export(**brief):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as archive:
        for name,content in generate(**brief).items():
            archive.writestr(name,content)
    return out.getvalue()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("brief",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    data=export(**json.loads(a.brief.read_text(encoding="utf-8")))
    with a.output.open("xb") as f:
        f.write(data)

if __name__=="__main__":
    main()
