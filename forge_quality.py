"""Deterministic static website checks. Browser and manual WCAG checks are separate."""
from html.parser import HTMLParser

class Inspect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
        self.ids=[]
        self.controls=[]
        self.labels=0
        self.unsafe=[]
        self.external=[]
        self.lang=""
        self.form_actions=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        self.tags.append(tag)
        if tag=="html":
            self.lang=attrs.get("lang","")
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag=="label":
            self.labels+=1
        if tag in ("input","select","textarea"):
            self.controls.append(bool(self.labels or attrs.get("aria-label")))
        if tag=="form":
            self.form_actions.append(attrs.get("action",""))
        if tag in {"script","iframe","object","embed","svg","base"} or any(k.startswith("on") for k in attrs):
            self.unsafe.append(tag)
        for key in ("src","href","action","formaction"):
            if key in attrs and attrs[key] not in {"style.css","/request"} and not attrs[key].startswith("#"):
                self.external.append(attrs[key])
    def handle_endtag(self,tag):
        if tag=="label":
            self.labels=max(0,self.labels-1)

def audit(files):
    parser=Inspect()
    parser.feed(files["index.html"])
    css=files["style.css"]
    checks=[
        ("document-language",bool(parser.lang)),
        ("single-main",parser.tags.count("main")==1),
        ("single-h1",parser.tags.count("h1")==1),
        ("page-title","title" in parser.tags),
        ("unique-ids",len(parser.ids)==len(set(parser.ids))),
        ("form-labels",all(parser.controls)),
        ("local-request-action",all(action=="/request" for action in parser.form_actions)),
        ("no-active-elements",not parser.unsafe),
        ("no-external-references",not parser.external),
        ("focus-style",":focus-visible" in css),
        ("motion-fallback","@keyframes" not in css or "prefers-reduced-motion:no-preference" in css),
    ]
    return {"kind":"static-generated-source-check","checks":[{"id":name,"status":"pass" if passed else "fail"} for name,passed in checks],"passed":sum(passed for _,passed in checks),"total":len(checks),"not_run":["per-project browser interaction","screen-reader/manual WCAG review","performance profiling","production security assessment"]}
