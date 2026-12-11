"""Original multipage static projects with validated local navigation."""
import re
from html import escape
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
        if not isinstance(p,dict) or set(p)!={"slug","title","body"}:
            raise ValueError("Invalid page")
        slug,title,body=p["slug"],p["title"],p["body"]
        if not isinstance(slug,str) or not 1<=len(slug)<=48 or not SLUG.fullmatch(slug) or slug in RESERVED or slug in seen:
            raise ValueError("Unique non-reserved lowercase page slug required")
        if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(body,str) or not 1<=len(body.strip())<=3000:
            raise ValueError("Page title and body required")
        seen.add(slug)
        result.append(dict(slug=slug,title=title.strip(),body=body.strip()))
    return result

def nav(pages,current="index"):
    if not pages:
        return ""
    links=[("index","Home")]+[(p["slug"],p["title"]) for p in pages]
    return '<nav class="forge-site-nav" aria-label="Site pages">'+"".join('<a data-forge-page="'+slug+'" href="'+slug+'.html"'+(' aria-current="page"' if slug==current else '')+'>'+escape(title)+'</a>' for slug,title in links)+'</nav>'

def render_pages(business,pages):
    result={}
    for p in pages:
        content="".join("<p>"+escape(line)+"</p>" for line in p["body"].splitlines() if line.strip())
        result[p["slug"]+".html"]='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(p["title"]+" — "+business)+'</title><link rel="stylesheet" href="style.css"></head><body><header>'+nav(pages,p["slug"])+'<h1>'+escape(p["title"])+'</h1></header><main>'+content+'</main></body></html>'
    return result

def preview_navigation(html):
    # Preview page picker is controlled by Forge; real links work in exports.
    return re.sub(r'<a data-forge-page="[^"]+" href="[^"]+"(?: aria-current="page")?>(.*?)</a>',r'<span>\1</span>',html,flags=re.S)

CSS=".forge-site-nav{display:flex;gap:1rem;flex-wrap:wrap;margin-bottom:2rem}.forge-site-nav a{color:#17212b;font-weight:600;padding:.3rem 0}.forge-site-nav a[aria-current=page]{text-decoration-thickness:3px;text-underline-offset:.3rem}.forge-site-nav span{color:#17212b}"
