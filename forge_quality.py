"""Deterministic static website checks. Browser and manual WCAG checks are separate."""
from html.parser import HTMLParser
from forge_media import clean_png
from forge_site_motion import SCRIPT,runtime
import zlib

class Inspect(HTMLParser):
    def __init__(self,allowed=None):
        super().__init__()
        self.allowed={"style.css","/request","/cart","/account","/estimate"}|set(allowed or [])
        self.tags=[]
        self.script_count=0
        self.ids=[]
        self.controls=[]
        self.labels=[]
        self.label_targets=set()
        self.labelable_ids=set()
        self.unsafe_form_attributes=[]
        self.unsafe=[]
        self.external=[]
        self.image_alts=[]
        self.lang=""
        self.form_actions=[]
        self.form_methods=[]
        self.form_overrides=[]
        self.fragment_links=[]
        self.links=[]
        self.link=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        self.tags.append(tag)
        if tag=="html":
            self.lang=attrs.get("lang","")
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag=="label":
            self.labels.append(attrs.get("for") if "for" in attrs else None)
            if "for" in attrs:
                self.label_targets.add(attrs.get("for") or "")
        input_type=(attrs.get("type") or "text").lower()
        if tag in ("input","select","textarea","button","meter","output","progress") and not (tag=="input" and input_type=="hidden"):
            if attrs.get("id"):
                self.labelable_ids.add(attrs["id"])
        if tag in ("input","select","textarea") and not (tag=="input" and input_type in {"hidden","submit","reset"}):
            implicit=any(target is None for target in self.labels)
            self.controls.append((bool(implicit or (attrs.get("aria-label") or "").strip() or (tag=="input" and input_type=="image" and (attrs.get("alt") or "").strip())),attrs.get("id"),(attrs.get("aria-labelledby") or "").split()))
        if tag=="a" and "href" in attrs:
            href=attrs.get("href")
            if isinstance(href,str) and href.startswith("#") and len(href)>1:
                self.fragment_links.append(href[1:])
            self.link={"text":[],"label":attrs.get("aria-label") or "","refs":(attrs.get("aria-labelledby") or "").split()}
            self.links.append(self.link)
        if tag=="form":
            self.form_actions.append(attrs.get("action",""))
            self.form_methods.append((attrs.get("method") or "").lower())
            if ("target" in attrs and attrs.get("target")!="_self") or ("enctype" in attrs and attrs.get("enctype")!="application/x-www-form-urlencoded") or "novalidate" in attrs:
                self.unsafe_form_attributes.append(tag)
        if any(key in attrs for key in ("formaction","formmethod","formenctype","formtarget","formnovalidate")):
            self.form_overrides.append(tag)
        approved_script=tag=="script" and attrs=={"src":SCRIPT,"defer":None} and SCRIPT in self.allowed and self.script_count==0
        if tag=="script":
            self.script_count+=1
        if (tag in {"script","iframe","object","embed","svg","base"} and not approved_script) or any(k.startswith("on") for k in attrs):
            self.unsafe.append(tag)
        if tag=="img":
            self.image_alts.append(bool((attrs.get("alt") or "").strip()))
            if self.link is not None:
                self.link["text"].append(attrs.get("alt") or "")
        for key in ("src","href","action","formaction"):
            if tag=="img" and key=="src" and isinstance(attrs.get(key),str) and attrs[key].startswith("data:image/png;base64,"):
                try:
                    clean_png(attrs[key].split(",",1)[1])
                    continue
                except (ValueError,TypeError,zlib.error):
                    pass
            if key in attrs and (not isinstance(attrs[key],str) or (attrs[key] not in self.allowed and not attrs[key].startswith("#"))):
                self.external.append(attrs[key])
    def handle_data(self,data):
        if self.link is not None:
            self.link["text"].append(data)
    def named_links(self):
        ids=set(self.ids)
        return all(link["label"].strip() or "".join(link["text"]).strip() or (link["refs"] and all(ref in ids for ref in link["refs"])) for link in self.links)
    def labelled_controls(self):
        ids=set(self.ids)
        return all(wrapped or (identity and identity in self.label_targets) or (refs and all(ref in ids for ref in refs)) for wrapped,identity,refs in self.controls)
    def handle_endtag(self,tag):
        if tag=="label" and self.labels:
            self.labels.pop()
        if tag=="a":
            self.link=None

def audit_page(files,name):
    allowed=[n for n in files if n.endswith(".html")]
    if SCRIPT in files and files[SCRIPT]==runtime():
        allowed.append(SCRIPT)
    parser=Inspect(allowed)
    parser.feed(files[name])
    css=files["style.css"]
    checks=[
        ("document-language",bool(parser.lang)),
        ("single-main",parser.tags.count("main")==1),
        ("single-h1",parser.tags.count("h1")==1),
        ("page-title","title" in parser.tags),
        ("unique-ids",len(parser.ids)==len(set(parser.ids))),
        ("form-labels",parser.labelled_controls()),
        ("explicit-label-targets",parser.label_targets<=parser.labelable_ids),
        ("native-request-form-attributes",not parser.unsafe_form_attributes),
        ("link-names",parser.named_links()),
        ("image-alternative-text",all(parser.image_alts)),
        ("local-request-action",all(action in {"/request","/cart","/estimate"} for action in parser.form_actions)),
        ("request-post-method",all(method=="post" for method in parser.form_methods)),
        ("no-form-overrides",not parser.form_overrides),
        ("local-fragment-targets",all(target in parser.ids for target in parser.fragment_links)),
        ("no-active-elements",not parser.unsafe),
        ("no-external-references",not parser.external),
        ("focus-style",":focus-visible" in css),
        ("motion-fallback","@keyframes" not in css or "prefers-reduced-motion:no-preference" in css),
    ]
    return {"kind":"static-generated-source-check","checks":[{"id":name,"status":"pass" if passed else "fail"} for name,passed in checks],"passed":sum(passed for _,passed in checks),"total":len(checks),"not_run":["per-project browser interaction","screen-reader/manual WCAG review","performance profiling","production security assessment"]}

def audit(files):
    names=["index.html"]+sorted(n for n in files if n.endswith(".html") and n!="index.html")
    reports={name:audit_page(files,name) for name in names}
    result=reports["index.html"].copy()
    if len(names)>1:
        result["checks"]=[dict(check,id=name+":"+check["id"]) for name in names for check in reports[name]["checks"]]
        result["passed"]=sum(r["passed"] for r in reports.values())
        result["total"]=sum(r["total"] for r in reports.values())
        result["pages"]={name:{"passed":r["passed"],"total":r["total"]} for name,r in reports.items()}
    return result
