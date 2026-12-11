"""File-specific research records; registration never approves or imports source."""
from copy import deepcopy
REPO="mdn/learning-area"
PIN="21973263ba859ff3477919087b488157f9d618a6"
LICENSE="670154e3538863b2d9891fd5483160fbdfc89164"
RECORDS=[
 {"id":"semantic-document","title":"Semantic document structure","path":"tools-testing/cross-browser-testing/accessibility/good-semantics.html","blob":"67265c99e15558f8649b86f45d82f08a814637c8","category":"accessibility example","decision":"candidate","review":"Inspected complete standalone file: headings and paragraphs only, no scripts, styles, forms, media or remote URLs in body. Generic instructional text; appropriate for static preview, not a complete business template."},
 {"id":"recipe-structure","title":"Recipe and ordered instructions","path":"html/introduction-to-html/html-text-formatting/text-complete.html","blob":"34d319d49f7537525e4c8f2cf64cad6182b8983d","category":"accessibility example","decision":"reference-only","review":"Inspected complete file: semantic headings, unordered and ordered lists, paragraphs. Contains recipe text adapted from other recipes and storage advice; use as structure reference only, do not automatically redistribute its content or present as verified business information."},
 {"id":"long-form-semantics","title":"Long-form heading structure","path":"accessibility/html/good-semantics.html","blob":"49d6426e93efb4d50ec83b210565457e70355ee3","category":"accessibility example","decision":"reference-only","review":"Inspected complete file: semantic headings and paragraphs. Long pirate-themed placeholder text has unclear upstream text provenance; no automatic import or redistribution."}
]
def catalog():
    return [dict(deepcopy(r),repository=REPO,sha=PIN,license="CC0-1.0",license_blob=LICENSE,source_url="https://github.com/"+REPO+"/blob/"+PIN+"/"+r["path"],license_url="https://github.com/"+REPO+"/blob/"+PIN+"/LICENSE") for r in RECORDS]
def register(service,token,id):
    _,role=service.auth.identity(token)
    if role!="admin":
        raise PermissionError("Administrator required")
    record=next((r for r in catalog() if r["id"]==id),None)
    if not record or record["decision"]!="candidate":
        raise ValueError("Only reviewed import candidates can be registered here")
    rid=service.register(token,REPO,record["category"],PIN,"CC0-1.0")
    return {"resource_id":rid,"sha":PIN,"path":record["path"],"status":service.governance.status(rid,PIN),"review":record["review"],"source_blob":record["blob"],"license_blob":LICENSE}
