"""Explain compatibility with the actual supported static target."""
from forge_upstream import Upstream
from forge_versions import Versions
from forge_templates import template
from forge_components import assemble
from forge_inventory import Inventory

def fragment_status(service,token,item):
    manifest=Versions(service).manifest(token,item["resource_id"],item["sha"])
    inventory=Inventory(service).get(token,item["resource_id"],item["sha"])
    packages=set()
    if inventory["status"]=="scanned":
        npm=inventory["result"]["manifests"].get("package.json",{})
        for group in npm.get("declared",{}).values():
            packages.update(group)
    hints=sorted(packages & {"react","react-dom","next","vue","nuxt","svelte","@sveltejs/kit","@angular/core","astro","tailwindcss","framer-motion","gsap","three"})
    return {"source_framework_hints":hints,"source_manifest_scanned":inventory["status"]=="scanned","id":item["id"],"path":item["path"],"sha":item["sha"],"target":"static-html-css","compatible":item["exportable"],"active":manifest["active_sha"]==item["sha"],"security":manifest["security"],"reason":"Sanitized static HTML; no source framework code or dependencies" if item["exportable"] else "License preview-only"}

def check(service,token,fragment_ids,component_blocks,layout):
    service.auth.identity(token)
    template(layout)
    if not isinstance(fragment_ids,list) or len(fragment_ids)>5 or any(type(i) is not int for i in fragment_ids) or len(set(fragment_ids))!=len(fragment_ids):
        raise ValueError("Invalid fragment selection")
    assemble(component_blocks)
    available={x["id"]:x for x in Upstream(service).list(token)}
    reports=[]
    for i in fragment_ids:
        row=available.get(i)
        reports.append(fragment_status(service,token,row) if row else {"id":i,"compatible":False,"reason":"Unavailable or revoked"})
    return {"target":"static-html-css+python-stdlib","compatible":all(r["compatible"] for r in reports),"fragments":reports,"first_party_components":[b["component"] for b in component_blocks or []],"layout":layout,"limitations":["No React/Vue/Svelte execution or conversion","Upstream advisories require review; source dependencies are not shipped in sanitized HTML","No arbitrary dependency resolution"]}
