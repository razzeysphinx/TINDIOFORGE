"""First-party templates and reusable sections; no third-party code or invented business facts."""
from html import escape
TEMPLATES={
 "grid":dict(name="Catalog grid",description="Responsive grid for products, menus and services",css=""),
 "editorial":dict(name="Editorial list",description="Single-column text-first layout",css="main ul{display:block}main li{margin-bottom:var(--forge-spacing);border-width:0 0 1px;padding-inline:0}header{max-width:48rem}"),
 "compact":dict(name="Compact catalog",description="Dense two-column catalog where space permits",css="main ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,10rem),1fr))}header,main{padding:clamp(1rem,3vw,2rem)}"),
 "split":dict(name="Split workspace",description="Two-column sections on wide screens; stacked on mobile",css="main{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:2rem}main>section{min-width:0}main>section:has(form){grid-column:1/-1}@media(max-width:720px){main{display:block}}"),
 "showcase":dict(name="Showcase",description="Large introduction and spacious section panels",css="header{padding-block:clamp(2rem,10vw,7rem)}header h1{font-size:clamp(2rem,6vw,4rem);line-height:1.1}main>section{padding:clamp(1rem,3vw,2rem);margin-bottom:2rem;border:1px solid #bbb;border-radius:var(--forge-radius)}"),
 "minimal":dict(name="Minimal service site",description="Centered narrow reading column",css="header,main{max-width:48rem}main ul{display:block}main li{border:0;border-bottom:1px solid #bbb;border-radius:0}main>section{margin-block:2rem}"),
 "sidebar":dict(name="Sidebar editorial",description="Introduction beside content on desktop; stacked on mobile",css="body{max-width:90rem;margin:auto}@media(min-width:1000px){body{display:grid;grid-template-columns:minmax(16rem,1fr) minmax(0,3fr)}header{align-self:start;margin:0}main{margin:0}}"),
 "portfolio":dict(name="Portfolio gallery",description="Large visual heading and spacious catalog",css="header h1{font-size:clamp(2rem,6vw,4.5rem)}main ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr))}main li{padding:2rem}"),
 "directory":dict(name="Directory",description="Compact readable rows for listings",css="main ul{display:block}main li{border:0;border-bottom:1px solid #bbb;border-radius:0;margin:0}"),
 "landing":dict(name="Landing page",description="Centered introduction and bold full-width sections",css="header{text-align:center;padding-block:clamp(2rem,8vw,6rem)}header h1{font-size:clamp(2rem,5vw,4rem)}main>section{margin-bottom:3rem}"),
 "broadsheet":dict(name="Broadsheet",description="Editorial typography and ruled content sections",css="header h1{font-family:Georgia,serif;font-size:clamp(2.4rem,6vw,4.8rem)}main>section{border-top:1px solid #aaa;padding-block:1.5rem}main ul{display:block}main li{border:0;border-bottom:1px solid #bbb}"),
 "studio":dict(name="Studio",description="Large centered masthead and spacious feature panels",css="header{text-align:center;padding-block:clamp(2rem,7vw,5rem)}header h1{font-size:clamp(2rem,5vw,4rem)}main>section{border:1px solid #bbb;padding:clamp(1rem,3vw,2rem);margin-bottom:2rem}"),
 "catalog-rail":dict(name="Catalog rail",description="Wide product grid and separated request area",css="header{max-width:90rem}main ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr))}main>section:has(form){border-top:2px solid var(--forge-accent);padding-top:2rem}"),
 "service-focus":dict(name="Service focus",description="Focused reading column with prominent service headings",css="header,main{max-width:58rem}main>section{margin-block:2rem}main h2{border-bottom:2px solid var(--forge-accent);padding-bottom:.5rem}"),
 "field-guide":dict(name="Field guide",description="Readable instruction-first layout with separated sections",css="header,main{max-width:64rem}main>section{border-top:1px solid #bbb;padding-block:1.5rem}main>section>ul{display:block}main>section>ul>li{margin-block:.75rem}"),
 "wide-exhibition":dict(name="Wide exhibition",description="Spacious masthead and adaptive product displays",css="header,main{max-width:88rem}header{padding-block:clamp(2rem,8vw,6rem)}header h1{font-size:clamp(2rem,6vw,4rem)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr))}"),
 "consultation":dict(name="Consultation",description="Readable service information and separated inquiry form",css="header,main{max-width:62rem}main>section{margin-block:2rem}main>section:has(form){border:1px solid #bbb;padding:clamp(1rem,4vw,2rem);border-radius:var(--forge-radius)}"),
 "index-cards":dict(name="Index cards",description="Compact responsive catalog with ruled section headings",css="header{padding-block:2rem}main>section>h2{border-bottom:1px solid #bbb;padding-bottom:.75rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr))}"),
 "reading-room":dict(name="Reading room",description="Comfortable text measure and spacious information",css="header,main{max-width:54rem}main>section>p{max-width:65ch;line-height:1.8}main>section{margin-block:2.5rem}"),
 "service-panels":dict(name="Service panels",description="Separated service and inquiry areas",css="main>section{padding:clamp(1rem,3vw,2rem);border:1px solid #bbb;border-radius:var(--forge-radius)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr))}"),
 "compact-guide":dict(name="Compact guide",description="Ordered information with modest vertical spacing",css="header,main{max-width:64rem}header{padding-block:1.5rem}main>section{margin-block:1rem}main>section>ul{display:block}main>section>ul>li{border-width:0 0 1px;padding:.75rem}"),
 "gallery-intro":dict(name="Gallery introduction",description="Large masthead with a flexible display grid",css="header{padding-block:clamp(2rem,7vw,5rem)}header h1{font-size:clamp(2rem,5vw,4rem)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr))}"),
 "reference-manual":dict(name="Reference manual",description="Ruled reading sections and compact reference lists",css="header,main{max-width:60rem}header{border-bottom:1px solid #bbb}main>section{margin-block:2rem}main>section>ul{display:block}main>section>ul>li{border-width:0 0 1px}"),
 "feature-led":dict(name="Feature-led",description="Prominent introduction with spacious feature panels",css="header{padding-block:clamp(2rem,7vw,5rem)}header p{max-width:55ch;font-size:1.125rem}main>section{margin-block:2.5rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr))}"),
 "inquiry-focus":dict(name="Inquiry focus",description="Readable service listings with a distinguished request form",css="header,main{max-width:65rem}main>section:has(>form){border-block:2px solid var(--forge-accent);padding-block:2rem}main>section>form{max-width:40rem}"),
 "wide-directory":dict(name="Wide directory",description="Wide masthead and dense adaptive directory",css="header,main{max-width:90rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr))}main>section>ul>li{padding:.8rem}"),
 "chaptered":dict(name="Chaptered",description="Ruled editorial sections with constrained heading measure",css="main>section{border-block-start:1px solid #bbb;margin-block:2rem;padding-block:1rem}main>section>h2{max-width:32ch}header h1{font-size:clamp(2rem,5vw,3.75rem)}"),
 "centered-cards":dict(name="Centered cards",description="Centered introduction with balanced adaptive content cards",css="header{text-align:center}header p{max-width:65ch;margin-inline:auto}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr))}main>section{margin-block:2rem}"),
 "quiet-studio":dict(name="Quiet studio",description="Narrow centered reading area with restrained visual rhythm",css="header,main{max-width:56rem}header{padding-block:3rem}main>section{margin-block:2rem}main>section>ul{display:block}main>section>ul>li{border-width:0 0 1px}"),
 "modular-catalog":dict(name="Modular catalog",description="Adaptable catalog cards and restrained panel grouping",css="main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr))}main>section>h2{margin-block-end:1.5rem}main>section:has(form){padding:clamp(1rem,3vw,2rem);border:1px solid #bbb}"),
 "service-ledger":dict(name="Service ledger",description="Compact ruled service entries and a readable inquiry column",css="header,main{max-width:68rem}main>section>ul{display:block}main>section>ul>li{border-width:0 0 1px;border-radius:0}main>section>form{max-width:42rem}"),
 "open-gallery":dict(name="Open gallery",description="Wide grid with generous whitespace and an understated masthead",css="header,main{max-width:90rem}header{padding-block:clamp(2rem,6vw,5rem)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));gap:2rem}"),
 "section-outline":dict(name="Section outline",description="Clearly outlined sections with readable heading hierarchy",css="main>section{border:1px solid #bbb;padding:clamp(1rem,3vw,2rem);margin-block:1rem}main>section>h2{border-inline-start:3px solid var(--forge-accent);padding-inline-start:.75rem}"),
 "briefing-page":dict(name="Briefing page",description="Editorial introductory text followed by compact content panels",css="header p{max-width:62ch}header{padding-block:2rem}main>section{border-block-start:1px solid #bbb;padding-block:1.5rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr))}"),
 "guidebook":dict(name="Guidebook",description="Readable introductory text and an indexed reference rhythm",css="header,main{max-width:64rem}header p{max-width:62ch}main>section{margin-block:2.5rem}main>section>ul{display:block;padding-inline-start:0}main>section>ul>li{border-width:0 0 1px;border-radius:0}"),
 "product-stage":dict(name="Product stage",description="Prominent catalog introduction with adaptable feature panels",css="header{padding-block:clamp(3rem,8vw,6rem)}header h1{font-size:clamp(2rem,6vw,4.5rem)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr))}main>section{margin-block:2rem}"),
 "compact-index":dict(name="Compact index",description="Dense but readable list with understated section divisions",css="header,main{max-width:70rem}header{padding-block:1.5rem}main>section{border-block-end:1px solid #bbb;padding-block:1rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem}"),
 "roomy-services":dict(name="Roomy services",description="Wide service cards with generous spacing and readable form",css="header,main{max-width:85rem}main>section{padding-block:clamp(1rem,4vw,3rem)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:1.5rem}main>section>form{max-width:44rem}"),
 "framed-editorial":dict(name="Framed editorial",description="Strong editorial heading measure and framed reading panels",css="header{border-block:1px solid #bbb;padding-block:2rem}header p{max-width:65ch}main>section{border-inline-start:1px solid #bbb;padding-inline-start:clamp(.75rem,3vw,2rem);margin-block:2rem}main>section>h2{max-width:32ch}"),
 "local-directory":dict(name="Local directory",description="Scannable business offerings and clearly separated inquiry area",css="header,main{max-width:78rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr))}main>section:has(>form){border-block-start:3px solid var(--forge-accent);padding-block:2rem}"),
 "business-brief":dict(name="Business brief",description="Concise masthead and clearly ruled service information",css="header,main{max-width:66rem}header{border-block-end:2px solid var(--forge-accent);padding-block:2rem}main>section{padding-block:1.5rem}"),
 "catalog-focus":dict(name="Catalog focus",description="Prominent adaptive product grid with separated inquiry",css="header,main{max-width:86rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1.25rem}main>section:has(form){max-width:50rem;margin-inline:auto}"),
 "service-notebook":dict(name="Service notebook",description="Narrow ruled reading and service entries",css="header,main{max-width:52rem}main>section>ul{display:block}main>section>ul>li{border-width:0 0 1px;border-radius:0}main>section{margin-block:2rem}"),
 "gallery-rail":dict(name="Gallery rail",description="Wide exhibition with compact introduction and bordered cards",css="header,main{max-width:92rem}header p{max-width:55ch}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:1.5rem}"),
 "plain-reference":dict(name="Plain reference",description="Restrained documentation layout with readable measure",css="header,main{max-width:58rem}main>section>ul{display:block}main>section>ul>li{border:0;padding:.5rem 0}main>section>h2{border-block-end:1px solid #bbb}"),
 "centered-inquiry":dict(name="Centered inquiry",description="Centered introduction with a bounded request panel",css="header{text-align:center}header p{max-width:60ch;margin-inline:auto}main>section:has(form){max-width:48rem;margin-inline:auto;padding:clamp(1rem,3vw,2rem);border:1px solid #bbb;border-radius:var(--forge-radius)}"),
 "open-cards":dict(name="Open cards",description="Generous card spacing and uncluttered sections",css="header{padding-block:clamp(2rem,6vw,4rem)}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:2rem}main>section{margin-block:2.5rem}"),
 "structured-briefing":dict(name="Structured briefing",description="Ruled information panels with emphasized headings",css="main>section{border-block-start:1px solid #bbb;padding-block:1.5rem}main>section>h2{border-inline-start:3px solid var(--forge-accent);padding-inline-start:.7rem}header p{max-width:64ch}"),
 "wide-service-index":dict(name="Wide service index",description="Broad compact service directory",css="header,main{max-width:88rem}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr))}main>section>ul>li{padding:.8rem}"),
 "editorial-showroom":dict(name="Editorial showroom",description="Large editorial headline and spacious product panels",css="header h1{font-size:clamp(2rem,6vw,4.2rem)}header{padding-block:clamp(2rem,7vw,5rem)}header p{max-width:62ch}main>section>ul{grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr))}"),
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
