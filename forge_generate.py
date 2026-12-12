"""Original, dependency-free static project generator."""
import argparse
import html
import io
import json
import re
import zipfile
from pathlib import Path
from forge_design import normalize,tokens,css_tokens
from forge_quality import audit
from forge_industries import PROFILES,profile,form_fields
from forge_templates import template,section_content,extra_sections,SECTIONS,DEFAULT_SECTIONS
from forge_motion import render as motion_render
from forge_components import assemble as component_assembly
from forge_business import normalize as business_normalize
from forge_pages import normalize as normalize_pages,nav,render_pages,page_styles
from forge_manifest import finalize
from forge_canvas import arrange
from forge_commerce import normalize as commerce_normalize,render as commerce_render
from forge_components import render as component_render
from inspect import signature
import forge_application as application_module

BLUEPRINTS={key:(profile(key)["catalog_label"],profile(key)["information_label"],profile(key)["accent"]) for key in PROFILES}

def generate(name, industry, description, items, accent=None, sections=None, design=None, layout="grid", content=None, effect=None, component_blocks=None, business_settings=None, pages=None, canvas=None, commerce=None, application=None):
    return _generate(**locals())

def build_with_extras(brief,blocks,css):
    # Bind against the public signature: caller-supplied raw HTML or CSS is never accepted.
    bound=signature(generate).bind(**brief)
    bound.apply_defaults()
    return _generate(**bound.arguments,external_blocks=blocks,external_css=css)

def _generate(name, industry, description, items, accent=None, sections=None, design=None, layout="grid", content=None, effect=None, component_blocks=None, business_settings=None, pages=None, canvas=None, commerce=None, application=None, external_blocks=None, external_css=""):
    if industry not in BLUEPRINTS or not isinstance(name,str) or not 1<=len(name.strip())<=100:
        raise ValueError("Invalid business")
    if not isinstance(description,str) or len(description)>2000 or not isinstance(items,list) or len(items)>100:
        raise ValueError("Invalid content")
    section, info, default=BLUEPRINTS[industry]
    chosen=template(layout)
    content=section_content(content)
    accent=accent or default
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",accent):
        raise ValueError("Invalid color")
    design=normalize(design)
    design_tokens=tokens(accent,design)
    cards=[]
    for item in items:
        if not isinstance(item,str) or not 1<=len(item.strip())<=200:
            raise ValueError("Invalid item")
        cards.append("<li>"+html.escape(item)+"</li>")
    business_settings=business_normalize(industry,items,business_settings)
    commerce=commerce_normalize(industry,items,commerce,business_settings)
    pages=normalize_pages(pages)
    application=application_module.normalize(application,items)
    title=html.escape(name)
    options="".join("<option>"+html.escape(item)+"</option>" for item in items)
    details=form_fields(industry)
    if business_settings["providers"]:
        details+='<label>Provider <select name="provider" aria-label="Provider" required><option value="">Choose provider</option>'+"".join('<option value="'+html.escape(p,quote=True)+'">'+html.escape(p)+'</option>' for p in business_settings["providers"])+'</select></label><p>Provider must offer the selected service. Requests are manually reviewed.</p>'
    form='<section><h2>Send a request</h2><form action="/request" method="post"><label>Name <input name="name" required maxlength="100"></label><label>Item <select name="item" aria-label="Item" required>'+options+'</select></label>'+details+'<button>Submit request</button></form><p>Requests require manual confirmation.</p></section>' if items else ""
    if commerce is not None:
        form=commerce_render(commerce)
    allowed=SECTIONS
    sections=DEFAULT_SECTIONS if sections is None else sections
    if not isinstance(sections,list) or any(not isinstance(s,str) or s not in allowed for s in sections) or len(set(sections))!=len(sections):
        raise ValueError("Invalid sections")
    blocks={"catalog":f'<section><h2>{section}</h2><ul>{"".join(cards)}</ul></section>',"information":f'<section><h2>{info}</h2><p>{html.escape(content["information"] or "Contact the business directly for current availability.")}</p></section>',"request":form,**extra_sections(content)}
    block_map={"section:"+s:blocks[s] for s in sections}
    _,component_css,component_blocks=component_assembly(component_blocks)
    for i,block in enumerate(component_blocks):
        block_map["component:"+str(i)]=component_render(block)
    motion_css=""
    if effect is not None:
        motion_html,motion_css,effect=motion_render(effect)
        block_map["effect"]=motion_html
    if application is not None:
        block_map['application']=application_module.render(application)
    block_map.update(external_blocks or {})
    body,canvas_css,canvas=arrange(block_map,canvas)
    main_attr=' class="forge-canvas"' if canvas is not None else ""
    page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><link rel="stylesheet" href="style.css"></head><body><header>{nav(pages)}<h1>{title}</h1><p>{html.escape(description)}</p></header><main{main_attr}>{body}</main></body></html>"""
    css=css_tokens(accent,design)+f"body{{margin:0;font:var(--forge-body_size,1rem)/var(--forge-line_height,1.6) var(--forge-font);color:var(--forge-foreground);background:var(--forge-background)}}header,main{{overflow-wrap:anywhere;padding:clamp(1rem,5vw,4rem);max-width:var(--forge-content_width,70rem);margin:auto}}header{{border-top:8px solid var(--forge-accent)}}ul{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:var(--forge-spacing);padding:0;list-style:none}}li{{border:1px solid #bbb;padding:var(--forge-spacing);border-radius:var(--forge-radius);overflow-wrap:anywhere}}label{{display:block;margin:1rem 0}}input,select,button{{font:inherit;max-width:100%;padding:.65rem;box-sizing:border-box}}button{{background:#17212b;color:white;border:1px solid #17212b;min-height:44px}}:focus-visible{{outline:3px solid #115e59;outline-offset:3px}}"
    css+=component_css+motion_css+chosen['css']+(page_styles(pages) if pages else '')+"details{padding:1rem 0;border-bottom:1px solid #bbb}summary{cursor:pointer;font-weight:600}"
    css+=external_css+canvas_css
    if design["palette"]!="paper":
        css+="a,.forge-site-nav a{color:var(--forge-link)}.forge-site-nav span{color:var(--forge-foreground)}button{background:var(--forge-foreground);color:var(--forge-background);border-color:var(--forge-foreground)}input,select{background:#fff;color:var(--forge-foreground)}:focus-visible{outline-color:var(--forge-link)}"
    if design["heading_font"]!="inherit":
        css+="h1,h2,h3,h4,h5,h6,header h1{font-family:var(--forge-heading_font)}"
    if design["heading_size"]!="standard":
        css+="header h1{font-size:var(--forge-heading_size)}"
    files={"forge_application.py":Path(__file__).with_name("forge_application.py").read_text(encoding="utf-8"),"forge_customer.py":Path(__file__).with_name("forge_customer.py").read_text(encoding="utf-8"),"forge_commerce.py":Path(__file__).with_name("forge_commerce.py").read_text(encoding="utf-8"),"forge_operator.py":Path(__file__).with_name("forge_operator.py").read_text(encoding="utf-8"),"forge_hours.py":Path(__file__).with_name("forge_hours.py").read_text(encoding="utf-8"),"forge_business.py":Path(__file__).with_name("forge_business.py").read_text(encoding="utf-8"),"forge_industries.py":Path(__file__).with_name("forge_industries.py").read_text(encoding="utf-8"),"index.html":page,"server.py":Path(__file__).with_name("export_request_server.py").read_text(encoding="utf-8"),"style.css":css,"tokens.json":json.dumps(design_tokens,indent=2),"DESIGN.md":f"# Original design\nIndustry: {industry}\nAccent: {accent}\nTypography: {design_tokens['font']}\nHeading font: {design_tokens['heading_font']}\nPalette: {design['palette']}\nLine height: {design_tokens['line_height']}\nBody size: {design_tokens['body_size']}\nHeading size: {design_tokens['heading_size']}\nContent width: {design_tokens['content_width']}\nSpacing: {design_tokens['spacing']}\nRadius: {design_tokens['radius']}\nMotion: {design_tokens['motion']} (honors reduced-motion preference)\nLayout: {layout}; semantic headings.\n","project.json":json.dumps(dict(name=name,industry=industry,description=description,items=items,accent=accent,sections=sections,design=design,layout=layout,content=content,effect=effect,component_blocks=component_blocks,business_settings=business_settings,pages=pages,canvas=canvas,commerce=commerce,application=application),ensure_ascii=False,indent=2),"README.md":"# Local website\nRun python server.py in this directory.\nLocal request intake persists in requests.db; manual confirmation required. No payments or confirmed bookings. Run python server.py --operator --port 8001 in a separate terminal, choose an operator password, and open http://127.0.0.1:8001 for an authenticated local inbox. Use python server.py --list-requests to view the local inbox via CLI; python server.py --set-status ID accepted (or declined) records a manual decision. Date/time requests are interpreted in the business server local timezone. Optional duration-aware shared and provider capacity and stock are enforced during operator acceptance. Accepted requests can be cancelled or fulfilled with --set-status ID cancelled or fulfilled; cancellation restores only recorded stock allocations. Use --history ID for status history. Configure operating hours, date exceptions, provider schedules and booking grid in Forge. Use --reschedule ID YYYY-MM-DD HH:MM (optional --provider NAME) and --booking-history ID. No automatic waitlist or notifications. Use python server.py --inventory, --set-stock ITEM QUANTITY, or --calendar for local operator views. No automatic customer notification, payments or inventory reservations on pending requests.\n"}
    if commerce is not None:
        files["README.md"]+="\nCart requests support multiple configured variants, server-calculated prices and operator acceptance. Contact email is local order-administration data. No payment, tax or shipping calculation.\n"
    if effect is not None:
        files["motion.json"]=json.dumps(effect,indent=2)
        files["DESIGN.md"]+="Optional first-party motion study: "+effect["effect"]+"; reduced-motion fallback.\n"
    if component_blocks:
        files["COMPONENTS.json"]=json.dumps(component_blocks,indent=2,ensure_ascii=False)
    if canvas is not None:
        files["LAYOUT.json"]=json.dumps(canvas,indent=2)
        files["DESIGN.md"]+="\nCustom responsive block order and widths; see LAYOUT.json.\n"
    if pages:
        files.update(render_pages(name,pages))
        files["DESIGN.md"]+="\nAdditional pages: "+", ".join(p["slug"] for p in pages)+".\n"
    files["QUALITY.json"]=json.dumps(audit(files),indent=2)
    return finalize(files)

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
