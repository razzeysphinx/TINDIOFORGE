"""Inventory actual generated runtime, not the upstream dependency tree."""
import hashlib,json

def finalize(files,attribution=None):
    attribution=attribution or []
    files["THIRD_PARTY.json"]=json.dumps(attribution,indent=2,ensure_ascii=False)
    inventory={"format_version":1,"target":"static-html-css+python-stdlib","runtime":{"python":">=3.10","third_party_packages":[]},"imported_static_fragments":attribution,"license_policy":"Imported notices in licenses/; first-party licensing is not asserted by this manifest.","files":[{"path":name,"sha256":hashlib.sha256(value.encode("utf-8")).hexdigest(),"bytes":len(value.encode("utf-8"))} for name,value in sorted(files.items()) if name!="DEPENDENCIES.json"]}
    files["DEPENDENCIES.json"]=json.dumps(inventory,indent=2,ensure_ascii=False)
    return files
