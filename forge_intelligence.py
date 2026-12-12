"""Deterministic brief planner. No external inference, fabricated copy or implicit application."""
import re
from forge_industries import PROFILES,profile
from forge_blueprints import recommend
from forge_design import DEFAULT
from forge_components import COMPONENTS
from forge_starters import get as starter
from forge_templates import TEMPLATES

ALIASES={
    "restaurant":("restaurant","coffee shop","cafe","café","bakery","food menu"),
    "clinic":("aesthetic clinic","medical clinic","clinic","dental","physiotherapy","wellness center"),
    "retail":("retail","e-commerce","ecommerce","online store","shop products","boutique"),
    "salon":("salon","barber","hair studio","nail studio"),
    "fitness":("fitness","gym","personal training","yoga","pilates"),
    "hotel":("hotel","resort","guesthouse","accommodation"),
    "rental":("rental","equipment hire","vehicle hire"),
    "professional":("professional services","consultancy","law firm","accounting firm","consulting"),
    "education":("education","school","training center","courses","tutoring"),
    "agency":("agency","design studio","software company","marketing agency"),
    "property":("real estate","property listings","property agency"),
    "nonprofit":("nonprofit","non-profit","charity","community organization"),
    "logistics":("logistics","freight forwarding","transportation company","courier service"),
    "manufacturing":("manufacturing","industrial supplier","production facility","fabrication"),
    "saas":("saas","software as a service","developer tool","software platform"),
    "public-services":("public services","government information","public information portal","municipal services"),
}
FEATURES={
 "booking":(("booking","appointment","reservation"),"Manual request intake with configurable availability; no automatic confirmations"),
 "commerce":(("shopping cart","checkout","e-commerce","ecommerce","online store","order"),"Retail cart requests, variant stock allocation and manual fulfillment available when configured; no payment, tax or shipping integration"),
 "estimate":(("estimate calculator","quote calculator","cost estimator","price estimator"),"Optional quantity estimate application with authored unit rates, quantity pricing tiers and up to four conditional fixed/per-unit add-ons; server calculated, no order or payment"),
 "payment":(("payment","payments","stripe","paypal"),"Not enabled; payments require separate authorization"),
 "reminders":(("reminder","reminders","sms","email notification","notifications"),"Not implemented; no messaging service"),
 "accounts":(("customer account","customer registration","member login"),"Optional local retail customer accounts, order history, password rotation and guarded closure; no email verification or password recovery"),
 "media":(("image","images","photo","photos","gallery","animation","motion"),"Original CSS studies, four local image modes and fourteen integrated image motion modes and restricted OBJ and embedded glTF/GLB triangle mesh viewers including local WebGL ripple, mosaic, a fixed textured cube and a 3D image carousel with Canvas fallback; image rights required, no general-purpose 3D formats, materials or video integration"),
 "faq":(("faq","frequently asked questions"),"Editable native disclosure section"),
 "about":(("about us","team","about page"),"Editable authored content or additional page"),
 "testimonials":(("testimonials","reviews"),"Optional first-party component; actual authorized quotes required"),
 "contact":(("contact","address","opening hours"),"Editable contact details and business information"),
 "multipage":(("multipage","multiple pages","additional pages"),"Up to six additional pages with custom navigation and responsive components"),
 "inventory":(("inventory","stock","stock management"),"Local stock constraints and retail variant stock audit; no external inventory sync"),
 "framework":(("react","vue","next.js","tailwind"),"Isolated optional export builds; interactive React/Vue/Next catalog, cart, estimate and booking-review enhancements, not a full SPA or arbitrary client-side editing"),
}

def has(text,phrase):
    return bool(re.search(r"(?<![\w-])"+re.escape(phrase)+r"(?![\w-])",text,re.I))

def plan(service,token,text):
    service.auth.identity(token)
    if not isinstance(text,str) or not 1<=len(text.strip())<=5000:
        raise ValueError("Brief must contain 1–5000 characters")
    fields={}
    body=[]
    for line in text.splitlines():
        m=re.fullmatch(r"\s*(name|industry|items|description|style|layout)\s*:\s*(.*?)\s*",line,re.I)
        if m:
            key=m[1].lower()
            if key in fields:
                raise ValueError("Duplicate structured brief field")
            fields[key]=m[2]
        else:
            body.append(line)
    prose="\n".join(body)+"\n"+fields.get("description","")+"\n"+fields.get("style","")
    candidates=[]
    for industry,aliases in ALIASES.items():
        matched=[a for a in aliases if has(prose,a)]
        if matched:
            candidates.append({"industry":industry,"matches":matched,"score":max(len(a.split()) for a in matched)*2+len(matched)})
    candidates.sort(key=lambda x:(-x["score"],x["industry"]))
    chosen=None
    if "industry" in fields:
        chosen=fields["industry"].strip().lower()
        if chosen not in PROFILES:
            raise ValueError("Structured industry must use a supported profile ID")
    elif candidates and (len(candidates)==1 or candidates[0]["score"]>candidates[1]["score"]):
        chosen=candidates[0]["industry"]
    questions=[]
    if not chosen:
        questions.append("Select the industry explicitly; the brief is ambiguous or unclassified.")
    name=fields.get("name","")
    description=fields.get("description","")
    items=[v.strip() for v in fields.get("items","").split("|") if v.strip()]
    if len(name)>100 or len(description)>2000 or len(items)>100 or any(len(v)>200 for v in items):
        raise ValueError("Structured brief field exceeds limit")
    if not name:
        questions.append("Enter the actual business name.")
    if not items:
        questions.append("Enter real products or services; do not invent them.")
    requested=[{"id":key,"status":status} for key,(terms,status) in FEATURES.items() if any(has(prose,term) for term in terms)]
    design={**DEFAULT,**(starter(chosen)["design"] if chosen else {})}
    if "layout" in fields:
        layout=fields["layout"].strip().lower()
        if layout not in TEMPLATES:
            raise ValueError("Structured layout must use a supported template ID")
    elif has(prose,"editorial duet"):
        design.update(font="editorial",density="spacious")
        layout="editorial-duet"
    elif has(prose,"service workbench"):
        layout="service-workbench"
    elif has(prose,"catalog workshop"):
        layout="catalog-workshop"
    elif any(has(prose,t) for t in ("premium","luxury","elegant","editorial")):
        design.update(font="editorial",density="spacious",radius="soft")
        layout="showcase"
    elif any(has(prose,t) for t in ("minimal","minimalist","clean")):
        layout="minimal"
    elif any(has(prose,t) for t in ("compact","dense")):
        design["density"]="compact"
        layout="compact"
    else:
        layout=None
    if any(has(prose,t) for t in ("animation","motion")):
        design["motion"]="fade"
    blueprint=recommend(service,token,chosen) if chosen else None
    if blueprint:
        blueprint["layout"]=layout or blueprint["starter_layout"]
        features={r["id"] for r in requested}
        feature_components={"booking":("booking-preparation","opening-hours"),"commerce":("return-policy","specification-table"),"accounts":("support-directory",),"inventory":("product-materials",),"testimonials":("testimonials",),"contact":("contact-details","accessibility-information"),"estimate":("fee-disclosures","service-options")}
        suggestions=blueprint["first_party_components"]
        existing={r["id"] for r in suggestions}
        for feature,components in feature_components.items():
            if feature not in features or (feature in {"commerce","accounts","inventory"} and chosen!="retail"):
                continue
            for component in components:
                if component not in existing and len(suggestions)<8:
                    component_name,reason,_=COMPONENTS[component]
                    suggestions.append(dict(id=component,name=component_name,reason=reason))
                    existing.add(component)
        questions.extend(blueprint["required_business_information"])
        for key in ("faq","about"):
            if key in features and key not in blueprint["sections"]:
                blueprint["sections"].append(key)
        if "estimate" in features:
            questions.append("Enter actual estimate unit rates, optional quantity tiers and add-on eligibility; no prices are inferred.")
    return {"method":"Deterministic keyword and explicit-field planner; review before applying","industry":chosen,"candidates":candidates,"fields":{"name":name,"description":description,"items":items},"blueprint":blueprint,"design":design,"requested_features":requested,"questions":questions,"warnings":["No business facts, testimonials, clinical claims or prices generated.","No spending, deployment, payments or notifications enabled."]}
