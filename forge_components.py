"""Configurable first-party UI components; text-only data, never arbitrary HTML."""
from html import escape
import json
MAX_COMPONENTS=12
COMPONENTS={
 "feature-grid":("Feature grid","Describe genuine products, benefits or service features","ul"),
 "process-steps":("Process steps","Explain the real customer journey in order","ol"),
 "price-list":("Price list","Publish user-supplied prices or quotations","dl"),
 "contact-details":("Contact details","Display user-provided address, hours or contact information","dl"),
 "faq-accordion":("FAQ accordion","Native disclosure controls for actual questions and answers","details"),
 "testimonials":("Testimonials","Publish only authentic quotes with permission","quotes"),
 "service-comparison":("Service comparison","Compare actual service options","dl"),
 "team-directory":("Team directory","List real team members and roles","ul"),
 "milestone-timeline":("Milestone timeline","Chronological events or project milestones","ol"),
 "specification-table":("Specification table","Label and value product specifications","table"),
 "notice-list":("Notice list","Operational notices or requirements","ul"),
 "resource-directory":("Resource directory","Describe resources without external links","ul"),
 "benefit-checklist":("Benefit checklist","List genuine advantages","ul"),
 "statistic-grid":("Statistic grid","Use verified numerical facts only","dl"),
 "opening-hours":("Opening hours","Enter actual published hours","dl"),
 "policy-summary":("Policy summary","Explain actual terms and conditions","details"),
 "portfolio-grid":("Portfolio grid","Describe completed work","ul"),
 "class-schedule":("Class schedule","List real sessions and times","table"),
 "equipment-directory":("Equipment directory","Describe available equipment","ul"),
 "donation-information":("Donation information","Explain approved donation processes; no payment integration","dl"),
 "hero-statement":("Hero statement","Introduce the actual offer and key message","hero"),
 "numbered-guide":("Numbered guide","Present genuine sequential instructions","steps"),
 "comparison-cards":("Comparison cards","Compare verified alternatives side by side","cards"),
 "service-highlights":("Service highlights","Describe actual services and distinguishing features","cards"),
 "credential-list":("Credential list","List verifiable qualifications or certifications","dl"),
 "availability-board":("Availability board","Publish actual schedule information; not live capacity","table"),
 "case-study":("Case study","Explain an authorized project and its real results","story"),
 "announcement-banner":("Announcement banner","Publish actual notices and relevant dates","banner"),
 "question-cards":("Question cards","Display common questions and actual answers","cards"),
 "value-proposition":("Value proposition","Describe supported benefits without unsupported claims","hero"),
 "deliverables-list":("Deliverables list","Describe agreed deliverables and scope","steps"),
 "community-programs":("Community programs","Describe real programs and eligibility","cards"),
 "preparation-checklist":("Preparation checklist","List actual requirements before a visit or purchase","checklist"),
 "onboarding-checklist":("Onboarding checklist","List real onboarding requirements","checklist"),
 "safety-notices":("Safety notices","Publish verified safety and operating information","callout"),
 "service-boundaries":("Service boundaries","Explain actual inclusions, restrictions and exclusions","callout"),
 "membership-options":("Membership options","Compare available memberships and terms","cards"),
 "support-directory":("Support directory","Explain available support channels and hours","dl"),
 "accessibility-information":("Accessibility information","Describe actual access arrangements and accommodations","dl"),
 "project-scope":("Project scope","List agreed project phases and deliverables","steps"),
 "application-requirements":("Application requirements","List real eligibility and supporting documents","checklist"),
 "booking-preparation":("Booking preparation","Explain actual booking preparation and restrictions","checklist"),
 "return-policy":("Return policy","Present verified return and exchange terms","details"),
 "care-instructions":("Care instructions","Explain genuine maintenance or care guidance","steps"),
 "service-coverage":("Service coverage","Describe actual supported locations or categories","cards"),
 "contact-escalation":("Contact escalation","Explain real support escalation steps","steps"),
 "product-materials":("Product materials","List verified materials or composition","table"),
 "operational-updates":("Operational updates","Display actual changes to business operations","callout"),
 "glossary-cards":("Glossary cards","Define industry terms using actual terminology","definition-cards"),
 "ingredient-guide":("Ingredient guide","Describe verified ingredients and preparation details","definition-cards"),
 "release-history":("Release history","Describe real release dates and changes","timeline"),
 "event-timeline":("Event timeline","List actual events in chronological order","timeline"),
 "decision-guide":("Decision guide","Explain alternatives and when each is appropriate","split-list"),
 "service-selection":("Service selection","Explain verified service eligibility and differences","split-list"),
 "inspection-points":("Inspection points","List real inspection requirements and observations","checklist"),
 "handover-guide":("Handover guide","Describe agreed handover steps","steps"),
 "course-outcomes":("Course outcomes","Describe actual learning outcomes without guarantees","cards"),
 "rental-conditions":("Rental conditions","Publish actual rental terms and restrictions","details"),
 "funding-disclosure":("Funding disclosure","Describe verified funding sources and use","dl"),
 "maintenance-log":("Maintenance log","Publish actual maintenance dates and work completed","table"),
 "service-facts":("Service facts","Summarize verified service facts in compact tiles","fact-tiles"),
 "facility-facts":("Facility facts","Describe actual facility features and capacities","fact-tiles"),
 "care-plan-overview":("Care plan overview","Describe general service stages, not personalized medical advice","timeline"),
 "delivery-stages":("Delivery stages","Describe actual fulfillment steps and timing","timeline"),
 "appointment-options":("Appointment options","Explain real appointment types, not live availability","split-list"),
 "participation-guide":("Participation guide","Explain actual participation requirements","checklist"),
 "quality-criteria":("Quality criteria","List documented quality requirements without unsupported guarantees","fact-tiles"),
 "learning-path":("Learning path","Describe real course progression","steps"),
 "project-brief":("Project brief","Explain actual objectives and constraints","split-list"),
 "service-notes":("Service notes","Display verified operational details","note-stack"),
 "visitor-guidelines":("Visitor guidelines","Display actual site rules and visitor information","note-stack"),
 "privacy-notice-summary":("Privacy notice summary","Summarize the business's actual data-handling practices; not a compliance guarantee","details"),
 "service-index":("Service index","Index actual services and descriptions","index-list"),
 "document-index":("Document index","List actual document titles and summaries; no invented download links","index-list"),
 "product-highlights":("Product highlights","Explain verified product characteristics in alternating panels","feature-pairs"),
 "project-showcase":("Project showcase","Present authorized work and actual outcomes","feature-pairs"),
 "workshop-outline":("Workshop outline","List actual sessions and preparation","index-list"),
 "process-comparison":("Process comparison","Describe real differences between available processes","feature-pairs"),
 "warranty-questions":("Warranty questions","Answer common questions using the actual warranty terms","compact-disclosure"),
 "admission-questions":("Admission questions","Explain actual admission requirements and processes","compact-disclosure"),
 "resource-use-guide":("Resource use guide","Explain actual access and use requirements","compact-disclosure"),
 "access-arrangements":("Access arrangements","Describe verified accommodations and access options","note-stack"),
 "collection-highlights":("Collection highlights","Describe actual collection items and attributes","cards"),
 "maintenance-schedule":("Maintenance schedule","Publish actual maintenance intervals and tasks","table"),
 "feature-matrix":("Feature matrix","Explain verified features and their associated details","matrix"),
 "policy-matrix":("Policy matrix","List actual policy topics and terms","matrix"),
 "equipment-specifications":("Equipment specifications","Publish verified specifications and limitations","matrix"),
 "visit-overview":("Visit overview","Explain actual visit requirements and what to expect","section-rail"),
 "service-journey":("Service journey","Describe actual stages of service delivery","section-rail"),
 "project-phases":("Project phases","Describe agreed phases and milestones","section-rail"),
 "key-takeaways":("Key takeaways","Summarize authored information in emphasized cards","summary-cards"),
 "program-highlights":("Program highlights","Describe actual program features","summary-cards"),
 "package-inclusions":("Package inclusions","List verified included services or products","summary-cards"),
 "support-questions":("Support questions","Answer genuine support questions","compact-disclosure"),
 "location-directory":("Location directory","List actual locations and details","index-list"),
 "session-preparation":("Session preparation","List actual preparation requirements","checklist"),
 "product-compatibility":("Product compatibility","Describe verified compatibility and restrictions","split-list"),
 "event-recap":("Event recap","Present documented events and outcomes","timeline"),
 "community-notices":("Community notices","Display actual community information","note-stack"),
 "service-commitments":("Service commitments","Describe actual agreed commitments without invented guarantees","callout"),
 "editorial-dossier":("Editorial dossier","Present authored background, evidence and context","editorial-dossier"),
 "project-retrospective":("Project retrospective","Explain documented outcomes and lessons","editorial-dossier"),
 "research-brief":("Research brief","Summarize actual findings and limitations","editorial-dossier"),
 "community-impact":("Community impact","Describe verified program outcomes and context","editorial-dossier"),
 "decision-notes":("Decision notes","Record real decisions and their rationale","editorial-dossier"),
 "service-options":("Service options","Compare actual offerings in modular panels","option-panels"),
 "product-variants":("Product variants","Explain actual variants; not live stock","option-panels"),
 "room-options":("Room options","Describe real accommodation choices; not live availability","option-panels"),
 "course-formats":("Course formats","Compare actual learning formats and requirements","option-panels"),
 "engagement-models":("Engagement models","Describe actual engagement models and boundaries","option-panels"),
 "implementation-path":("Implementation path","Describe actual sequential implementation milestones","stage-path"),
 "customer-onboarding":("Customer onboarding","Explain the actual onboarding sequence","stage-path"),
 "order-journey":("Order journey","Explain actual fulfillment stages; not live tracking","stage-path"),
 "enrollment-path":("Enrollment path","Explain actual enrollment stages and requirements","stage-path"),
 "equipment-handover":("Equipment handover","List actual handover stages and checks","stage-path"),
 "service-disclosures":("Service disclosures","Present actual conditions and limitations","reference-ledger"),
 "fee-disclosures":("Fee disclosures","Publish actual fees and billing conditions","reference-ledger"),
 "data-retention-details":("Data retention details","Explain actual retention practices; no compliance guarantee","reference-ledger"),
 "access-requirements":("Access requirements","List actual access conditions and supporting details","reference-ledger"),
 "operating-constraints":("Operating constraints","Describe documented limits and operating conditions","reference-ledger"),
}
def catalog():
    return [dict(id=k,name=v[0],description=v[1],pattern=v[2],properties=["title","rows"],source="Forge first-party",framework="HTML/CSS",dependencies=[],version=1) for k,v in COMPONENTS.items()]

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
    if kind=="details":
        body="".join("<details><summary>"+escape(r["label"])+"</summary><p>"+escape(r["value"])+"</p></details>" for r in block["rows"])
    elif kind=="quotes":
        body="".join("<figure><blockquote><p>"+escape(r["value"])+"</p></blockquote><figcaption>"+escape(r["label"])+"</figcaption></figure>" for r in block["rows"])
    elif kind=="table":
        body="<table><caption>"+escape(block["title"])+" details</caption><tbody>"+"".join("<tr><th scope=\"row\">"+escape(r["label"])+"</th><td>"+escape(r["value"])+"</td></tr>" for r in block["rows"])+"</tbody></table>"
    elif kind=="hero":
        body='<div class="forge-hero-points">'+"".join('<div><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></div>' for r in block["rows"])+'</div>'
    elif kind=="cards":
        body='<div class="forge-comparison-cards">'+"".join('<article><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></article>' for r in block["rows"])+'</div>'
    elif kind=="steps":
        body='<ol class="forge-numbered-guide">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ol>'
    elif kind=="story":
        body='<div class="forge-story">'+"".join('<div><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></div>' for r in block["rows"])+'</div>'
    elif kind=="banner":
        body='<div class="forge-announcement">'+"".join('<div><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></div>' for r in block["rows"])+'</div>'
    elif kind=="checklist":
        body='<ul class="forge-checklist">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ul>'
    elif kind=="callout":
        body='<div class="forge-callout">'+"".join('<div><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></div>' for r in block["rows"])+'</div>'
    elif kind=="matrix":
        body='<dl class="forge-matrix">'+"".join('<div><dt>'+escape(r["label"])+'</dt><dd>'+escape(r["value"])+'</dd></div>' for r in block["rows"])+'</dl>'
    elif kind=="section-rail":
        body='<ol class="forge-section-rail">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ol>'
    elif kind=="summary-cards":
        body='<div class="forge-summary-cards">'+"".join('<article><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></article>' for r in block["rows"])+'</div>'
    elif kind=="index-list":
        body='<ol class="forge-index-list">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ol>'
    elif kind=="feature-pairs":
        body='<div class="forge-feature-pairs">'+"".join('<article><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></article>' for r in block["rows"])+'</div>'
    elif kind=="compact-disclosure":
        body='<div class="forge-compact-disclosure">'+"".join('<details><summary>'+escape(r["label"])+'</summary><p>'+escape(r["value"])+'</p></details>' for r in block["rows"])+'</div>'
    elif kind=="fact-tiles":
        body='<dl class="forge-fact-tiles">'+"".join('<div><dt>'+escape(r["label"])+'</dt><dd>'+escape(r["value"])+'</dd></div>' for r in block["rows"])+'</dl>'
    elif kind=="note-stack":
        body='<ul class="forge-note-stack">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ul>'
    elif kind=="definition-cards":
        body='<dl class="forge-definition-cards">'+"".join('<div><dt>'+escape(r["label"])+'</dt><dd>'+escape(r["value"])+'</dd></div>' for r in block["rows"])+'</dl>'
    elif kind=="timeline":
        body='<ol class="forge-timeline">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ol>'
    elif kind=="split-list":
        body='<dl class="forge-split-list">'+"".join('<div><dt>'+escape(r["label"])+'</dt><dd>'+escape(r["value"])+'</dd></div>' for r in block["rows"])+'</dl>'
    elif kind=="editorial-dossier":
        body='<div class="forge-editorial-dossier">'+"".join('<article><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></article>' for r in block["rows"])+'</div>'
    elif kind=="option-panels":
        body='<ul class="forge-option-panels">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ul>'
    elif kind=="stage-path":
        body='<ol class="forge-stage-path">'+"".join('<li><h3>'+escape(r["label"])+'</h3><p>'+escape(r["value"])+'</p></li>' for r in block["rows"])+'</ol>'
    elif kind=="reference-ledger":
        body='<dl class="forge-reference-ledger">'+"".join('<div><dt>'+escape(r["label"])+'</dt><dd>'+escape(r["value"])+'</dd></div>' for r in block["rows"])+'</dl>'
    elif kind=="dl":
        body="<dl>"+"".join("<div><dt>"+escape(r["label"])+"</dt><dd>"+escape(r["value"])+"</dd></div>" for r in block["rows"])+"</dl>"
    else:
        body="<"+kind+">"+"".join("<li><h3>"+escape(r["label"])+"</h3><p>"+escape(r["value"])+"</p></li>" for r in block["rows"])+"</"+kind+">"
    return '<section class="forge-component forge-component-'+block["component"]+'"><h2>'+escape(block["title"])+"</h2>"+body+"</section>"

CSS=".forge-component h3{margin:0 0 .5rem}.forge-component dl{margin:0}.forge-component dl div{border-bottom:1px solid #bbb;padding:var(--forge-spacing,1rem) 0}.forge-component dt{font-weight:700}.forge-component dd{margin:.35rem 0 0;overflow-wrap:anywhere}.forge-component ol{padding-left:1.6rem}.forge-component li{overflow-wrap:anywhere}.forge-component table{width:100%;border-collapse:collapse;table-layout:fixed}.forge-component th,.forge-component td{text-align:left;border-bottom:1px solid #bbb;padding:.65rem;overflow-wrap:anywhere}.forge-component figure{margin:1rem 0;padding:1rem;border-inline-start:4px solid var(--forge-accent,#555)}.forge-component blockquote{margin:0}.forge-component figcaption{font-weight:600;margin-top:.5rem}.forge-component details{margin:.5rem 0;padding:.75rem;border:1px solid #bbb}.forge-component summary{cursor:pointer;font-weight:600}.forge-component-milestone-timeline li{border-inline-start:3px solid var(--forge-accent,#555)}"

CSS+=".forge-hero-points,.forge-comparison-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:var(--forge-spacing,1rem)}.forge-hero-points>div{border-top:3px solid var(--forge-accent,#555);padding:1rem 0}.forge-comparison-cards article{border:1px solid #bbb;border-radius:var(--forge-radius,8px);padding:var(--forge-spacing,1rem);min-width:0}.forge-numbered-guide{counter-reset:guide;list-style:none;padding:0!important}.forge-numbered-guide li{counter-increment:guide;display:grid;grid-template-columns:2.5rem minmax(0,1fr);column-gap:1rem}.forge-numbered-guide li:before{content:counter(guide);grid-row:span 2;font-weight:700;font-size:1.25rem}.forge-numbered-guide li p{margin:0}.forge-story>div{max-width:65ch;border-inline-start:3px solid var(--forge-accent,#555);padding-inline-start:1rem;margin-block:1rem}.forge-announcement{border:2px solid var(--forge-accent,#555);padding:1rem;border-radius:var(--forge-radius,8px)}"
CSS+=".forge-component .forge-checklist{display:block;list-style:disc;padding-inline-start:1.6rem}.forge-component .forge-checklist li{display:list-item;border:0;margin-block:1rem;padding:0;overflow-wrap:anywhere}.forge-checklist li::marker{color:var(--forge-accent,#555)}.forge-callout>div{border-inline-start:4px solid var(--forge-accent,#555);padding:var(--forge-spacing,1rem);margin-block:.75rem;overflow-wrap:anywhere}"
CSS+=".forge-component .forge-definition-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:var(--forge-spacing,1rem)}.forge-component .forge-definition-cards>div{min-width:0;border:1px solid #bbb;padding:1rem;border-radius:var(--forge-radius,8px)}.forge-component .forge-timeline{display:block;padding-inline-start:1.6rem}.forge-component .forge-timeline>li{display:list-item;list-style:decimal;border:0;border-inline-start:2px solid var(--forge-accent,#555);border-radius:0;margin-block:.75rem;padding:.5rem 1rem}.forge-component .forge-timeline>li p{margin-block:.4rem}.forge-component .forge-split-list>div{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:1rem}.forge-component .forge-split-list dd{margin:0}@media(max-width:640px){.forge-component .forge-split-list>div{grid-template-columns:minmax(0,1fr);gap:.35rem}}"
CSS+=".forge-component .forge-fact-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr));gap:var(--forge-spacing,1rem)}.forge-component .forge-fact-tiles>div{min-width:0;border-block-start:3px solid var(--forge-accent,#555);border-bottom:0;padding:1rem .5rem}.forge-fact-tiles dt{font-size:.9rem}.forge-fact-tiles dd{font-weight:600;font-size:1.1rem}.forge-component .forge-note-stack{display:block;padding:0;list-style:none}.forge-component .forge-note-stack>li{border:0;border-block-end:1px solid #bbb;border-radius:0;padding:1rem 0}.forge-note-stack p{margin-block:.35rem}"
CSS+=".forge-component .forge-index-list{display:block;padding-inline-start:1.8rem}.forge-index-list>li{display:list-item;list-style:decimal;border:0;border-block-end:1px solid #bbb;border-radius:0;padding:.75rem .5rem}.forge-index-list li::marker{font-weight:bold}.forge-index-list p{margin-block:.3rem}.forge-feature-pairs>article{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:1rem;border-block-start:1px solid #bbb;padding:1.5rem 0}.forge-feature-pairs>article:nth-child(even){grid-template-columns:minmax(0,3fr) minmax(0,2fr)}.forge-feature-pairs>article p{margin:0}.forge-compact-disclosure details{border:0;border-block-end:1px solid #bbb;margin:0;padding:.75rem 0}.forge-compact-disclosure summary{min-height:44px;align-content:center}.forge-compact-disclosure p{margin:.25rem 0 .75rem}@media(max-width:640px){.forge-feature-pairs>article,.forge-feature-pairs>article:nth-child(even){grid-template-columns:minmax(0,1fr);gap:.3rem}}"
CSS+=".forge-component .forge-matrix{border:1px solid #bbb;border-radius:var(--forge-radius,8px);overflow-wrap:anywhere}.forge-component .forge-matrix>div{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:1rem;padding:.75rem}.forge-matrix>div:last-child{border-bottom:0}.forge-matrix dd{margin:0}.forge-component .forge-section-rail{display:block;padding-inline-start:2rem}.forge-section-rail>li{display:list-item;list-style:decimal;border:0;border-inline-start:2px solid var(--forge-accent,#555);border-radius:0;padding:.75rem 1rem;margin-block:.5rem}.forge-section-rail li::marker{font-weight:700}.forge-section-rail p{margin-block:.25rem}.forge-summary-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:var(--forge-spacing,1rem)}.forge-summary-cards>article{min-width:0;padding:1rem;border:1px solid #bbb;border-block-start:3px solid var(--forge-accent,#555);border-radius:var(--forge-radius,8px)}@media(max-width:640px){.forge-component .forge-matrix>div{grid-template-columns:minmax(0,1fr);gap:.3rem}}"
CSS+=".forge-editorial-dossier{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--forge-spacing,1rem)}.forge-editorial-dossier>article{min-width:0;overflow-wrap:anywhere;border-block-start:2px solid var(--forge-accent,#555);padding-block:1rem}.forge-editorial-dossier>article:first-child{grid-column:1/-1;font-size:1.1em}.forge-editorial-dossier p{margin-block:.5rem}.forge-component .forge-option-panels{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:var(--forge-spacing,1rem);padding:0;list-style:none}.forge-option-panels>li{min-width:0;border:1px solid #bbb;border-radius:var(--forge-radius,8px);padding:1rem}.forge-option-panels>li h3{border-block-end:2px solid var(--forge-accent,#555);padding-block-end:.5rem}.forge-component .forge-stage-path{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:1rem;padding-inline-start:1.8rem}.forge-stage-path>li{display:list-item;list-style:decimal;min-width:0;border:0;border-block-start:2px solid var(--forge-accent,#555);border-radius:0;padding:.75rem .5rem}.forge-stage-path>li::marker{font-weight:700}.forge-component .forge-reference-ledger>div{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:1rem;padding:.75rem;min-width:0;overflow-wrap:anywhere}.forge-reference-ledger>div:nth-child(odd){border-inline-start:3px solid var(--forge-accent,#555)}.forge-reference-ledger dd{margin:0}@media(max-width:640px){.forge-editorial-dossier,.forge-component .forge-reference-ledger>div{grid-template-columns:minmax(0,1fr);gap:.5rem}}"
def assemble(blocks=None):
    if blocks is None:
        blocks=[]
    if not isinstance(blocks,list) or len(blocks)>MAX_COMPONENTS:
        raise ValueError("Maximum twelve reusable components")
    validated=[normalize(b) for b in blocks]
    return "".join(render(b) for b in validated),CSS if validated else "",validated

def preview(block):
    return {"html":'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><style>body{font:16px system-ui;padding:1rem;color:#17212b}'+CSS+'</style><main>'+render(block)+'</main></html>',"config":normalize(block)}

class ComponentPresets:
    """Private authored block snapshots. Projects copy values, never live references."""
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS component_preset(
          id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,block TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,
          UNIQUE(owner,name))""")
    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,block=json.loads(b),revision=r) for i,n,b,r in self.db.execute("SELECT id,name,block,revision FROM component_preset WHERE owner=? ORDER BY name,id",(owner,))]
    def save(self,token,name,block,preset_id=None,revision=None):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:
            raise ValueError("Preset name required")
        name=name.strip()
        payload=json.dumps(normalize(block),ensure_ascii=False)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if preset_id is None:
                if revision is not None:
                    raise ValueError("Unexpected revision")
                if self.db.execute("SELECT count(*) FROM component_preset WHERE owner=?",(owner,)).fetchone()[0]>=100:
                    raise ValueError("Maximum 100 saved components")
                pid=self.db.execute("INSERT INTO component_preset(owner,name,block) VALUES (?,?,?)",(owner,name,payload)).lastrowid
                return dict(id=pid,revision=1)
            if type(preset_id) is not int or type(revision) is not int or revision<1:
                raise ValueError("Invalid preset revision")
            if self.db.execute("UPDATE component_preset SET name=?,block=?,revision=revision+1 WHERE owner=? AND id=? AND revision=?",(name,payload,owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Preset unavailable or revision conflict")
            return dict(id=preset_id,revision=revision+1)
    def remove(self,token,preset_id,revision):
        owner,_=self.service.auth.identity(token)
        if type(preset_id) is not int or type(revision) is not int:
            raise ValueError("Invalid preset identity")
        with self.db:
            if self.db.execute("DELETE FROM component_preset WHERE owner=? AND id=? AND revision=?",(owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Preset unavailable or revision conflict")
        return {"ok":True}


def normalize_section(section):
    """Only authored blocks and validated layout, never executable code or project secrets."""
    from forge_canvas import arrange
    if not isinstance(section,dict) or set(section)!={"blocks","canvas"}:
        raise ValueError("Invalid section snapshot")
    _,_,blocks=assemble(section["blocks"])
    if not 2<=len(blocks)<=MAX_COMPONENTS:
        raise ValueError("Sections require two to twelve components")
    plan=section["canvas"]
    if not isinstance(plan,list):
        raise ValueError("Section layout required")
    _,_,validated=arrange({"component:"+str(i):"" for i in range(len(blocks))},plan)
    return {"blocks":blocks,"canvas":validated}

def section_preview(section,theme=None):
    """Render a validated snapshot without storing it or changing any project."""
    from forge_canvas import arrange
    config=normalize_section(section)
    body,canvas_css,_=arrange({"component:"+str(i):render(block) for i,block in enumerate(config["blocks"])},config["canvas"])
    preview_css="body{font:16px system-ui;padding:1rem;color:#17212b}"
    if theme is not None:
        from forge_design import css_tokens,normalize
        if not isinstance(theme,dict) or set(theme)!={"accent","design"}:
            raise ValueError("Invalid preview theme")
        design=normalize(theme["design"])
        preview_css=css_tokens(theme["accent"],design)+"body{margin:0;font:var(--forge-body_size,1rem)/var(--forge-line_height,1.6) var(--forge-font);color:var(--forge-foreground);background:var(--forge-background)}main{overflow-wrap:anywhere;padding:clamp(1rem,5vw,4rem);max-width:var(--forge-content_width,70rem);margin:auto}ul{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:var(--forge-spacing);padding:0;list-style:none}li{border:1px solid #bbb;padding:var(--forge-spacing);border-radius:var(--forge-radius);overflow-wrap:anywhere}a{color:var(--forge-link)}:focus-visible{outline:3px solid var(--forge-link);outline-offset:3px}"
        if design["heading_font"]!="inherit":
            preview_css+="h1,h2,h3,h4,h5,h6{font-family:var(--forge-heading_font)}"
    return {"html":'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>Reusable section preview</title><style>'''+preview_css+CSS+canvas_css+'</style><main class="forge-canvas">'+body+'</main></html>',"config":config}


class SectionPresets:
    """Private, revisioned multi-block snapshots with copied responsive layouts."""
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS section_preset(
          id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,snapshot TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,
          UNIQUE(owner,name))""")
    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,section=json.loads(s),revision=r) for i,n,s,r in self.db.execute("SELECT id,name,snapshot,revision FROM section_preset WHERE owner=? ORDER BY name,id",(owner,))]
    def save(self,token,name,section,preset_id=None,revision=None):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:
            raise ValueError("Section name required")
        name=name.strip()
        payload=json.dumps(normalize_section(section),ensure_ascii=False)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if preset_id is None:
                if revision is not None:
                    raise ValueError("Unexpected revision")
                if self.db.execute("SELECT count(*) FROM section_preset WHERE owner=?",(owner,)).fetchone()[0]>=50:
                    raise ValueError("Maximum 50 saved sections")
                pid=self.db.execute("INSERT INTO section_preset(owner,name,snapshot) VALUES (?,?,?)",(owner,name,payload)).lastrowid
                return dict(id=pid,revision=1)
            if type(preset_id) is not int or type(revision) is not int or revision<1:
                raise ValueError("Invalid section revision")
            if self.db.execute("UPDATE section_preset SET name=?,snapshot=?,revision=revision+1 WHERE owner=? AND id=? AND revision=?",(name,payload,owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Section unavailable or revision conflict")
            return dict(id=preset_id,revision=revision+1)
    def remove(self,token,preset_id,revision):
        owner,_=self.service.auth.identity(token)
        if type(preset_id) is not int or type(revision) is not int:
            raise ValueError("Invalid section identity")
        with self.db:
            if self.db.execute("DELETE FROM section_preset WHERE owner=? AND id=? AND revision=?",(owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Section unavailable or revision conflict")
        return {"ok":True}
