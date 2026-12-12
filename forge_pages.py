"""Original multipage static projects with validated local navigation."""
import re
from html import escape
from forge_components import assemble as component_assembly,render as component_render,CSS as component_css
from forge_canvas import arrange,CSS as canvas_css
SLUG=re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
RESERVED={"index","style","server","request","project","tokens","quality","motion","components","licenses"}

def normalize(pages=None):
    if pages is None:
        return []
    if not isinstance(pages,list) or len(pages)>6:
        raise ValueError("Maximum six additional pages")
    result=[]
    seen=set()
    for p in pages:
        if not isinstance(p,dict) or not {"slug","title","body"}<=set(p) or set(p)-{"slug","title","body","nav_label","show_in_nav","description","component_blocks","canvas"}:
            raise ValueError("Invalid page")
        slug,title,body=p["slug"],p["title"],p["body"]
        if not isinstance(slug,str) or not 1<=len(slug)<=48 or not SLUG.fullmatch(slug) or slug in RESERVED or slug in seen:
            raise ValueError("Unique non-reserved lowercase page slug required")
        if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(body,str) or not 1<=len(body.strip())<=3000:
            raise ValueError("Page title and body required")
        seen.add(slug)
        page=dict(slug=slug,title=title.strip(),body=body.strip())
        for key,limit in (("nav_label",60),("description",200)):
            if key in p:
                value=p[key]
                if not isinstance(value,str) or len(value)>limit:
                    raise ValueError("Invalid page metadata")
                page[key]=value.strip()
        if "show_in_nav" in p:
            if type(p["show_in_nav"]) is not bool:
                raise ValueError("Invalid navigation visibility")
            page["show_in_nav"]=p["show_in_nav"]
        if "component_blocks" in p:
            _,_,page["component_blocks"]=component_assembly(p["component_blocks"])
        if "canvas" in p:
            blocks=page_blocks(page)
            _,_,page["canvas"]=arrange(blocks,p["canvas"])
        result.append(page)
    return result

def normalize_navigation(rows):
    """Validate only local page identifiers and navigation metadata."""
    if not isinstance(rows,list) or len(rows)>6:
        raise ValueError("Maximum six page navigation entries")
    result=[]
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"slug","nav_label","show_in_nav"}:
            raise ValueError("Invalid navigation entry")
        slug,label,visible=row["slug"],row["nav_label"],row["show_in_nav"]
        if not isinstance(slug,str) or not 1<=len(slug)<=48 or not SLUG.fullmatch(slug) or slug in RESERVED or slug in seen:
            raise ValueError("Unique local page slug required")
        if not isinstance(label,str) or len(label)>60 or type(visible) is not bool:
            raise ValueError("Invalid navigation metadata")
        seen.add(slug)
        result.append(dict(slug=slug,nav_label=label.strip(),show_in_nav=visible))
    return result

def nav(pages,current="index"):
    if not pages:
        return ""
    links=[("index","Home")]+[(p["slug"],p.get("nav_label") or p["title"]) for p in pages if p.get("show_in_nav",True)]
    return '<nav class="forge-site-nav" aria-label="Site pages">'+"".join('<a data-forge-page="'+slug+'" href="'+slug+'.html"'+(' aria-current="page"' if slug==current else '')+'>'+escape(title)+'</a>' for slug,title in links)+'</nav>'

def page_blocks(p):
    blocks={"body":'<section aria-label="Page content">'+"".join("<p>"+escape(line)+"</p>" for line in p["body"].splitlines() if line.strip())+"</section>"}
    for i,block in enumerate(p.get("component_blocks",[])):
        blocks["component:"+str(i)]=component_render(block)
    return blocks

def render_pages(business,pages):
    result={}
    for p in pages:
        content,_,plan=arrange(page_blocks(p),p.get("canvas"))
        meta='<meta name="description" content="'+escape(p.get("description",""),quote=True)+'">' if p.get("description") else ""
        main='<main class="forge-canvas">' if plan is not None else '<main>'
        result[p["slug"]+".html"]='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+meta+'<title>'+escape(p["title"]+" — "+business)+'</title><link rel="stylesheet" href="style.css"></head><body><header>'+nav(pages,p["slug"])+'<h1>'+escape(p["title"])+'</h1></header>'+main+content+'</main></body></html>'
    return result

def preview_navigation(html):
    # Preview page picker is controlled by Forge; real links work in exports.
    return re.sub(r'<a data-forge-page="[^"]+" href="[^"]+"(?: aria-current="page")?>(.*?)</a>',r'<span>\1</span>',html,flags=re.S)

CSS=".forge-site-nav{display:flex;gap:1rem;flex-wrap:wrap;margin-bottom:2rem}.forge-site-nav a{color:#17212b;font-weight:600;padding:.3rem 0}.forge-site-nav a[aria-current=page]{text-decoration-thickness:3px;text-underline-offset:.3rem}.forge-site-nav span{color:#17212b}"

def page_styles(pages):
    return CSS+(component_css if any(p.get("component_blocks") for p in pages) else "")+(canvas_css if any(p.get("canvas") is not None for p in pages) else "")
