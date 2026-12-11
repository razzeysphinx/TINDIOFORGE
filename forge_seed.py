"""Seed inspected research references without approving or importing code."""
from pathlib import Path
import json

REFERENCE={
 "nextlevelbuilder/ui-ux-pro-max-skill":("design intelligence","MIT"),
 "voltagent/awesome-design-md":("design reference","MIT"),
 "pbakaus/impeccable":("quality tooling","Apache-2.0"),
 "leonxlnx/taste-skill":("design and motion reference","MIT"),
 "motionsites-ai/claude-skill":("motion reference","MIXED"),
 "hypit-ai/hypit":("media reference","RESTRICTED"),
}
def seed(service,token):
    _,role=service.auth.identity(token)
    if role!="admin":
        raise PermissionError("Administrator required")
    pins=json.loads((Path(__file__).parent/"docs/research/upstream-pins.json").read_text(encoding="utf-8"))
    if set(p["n"].lower() for p in pins)!=set(REFERENCE):
        raise ValueError("Curated reference manifest mismatch")
    result=[]
    for pin in pins:
        name=pin["n"].lower()
        category,license_id=REFERENCE[name]
        existing=service.registry.db.execute("SELECT r.id,v.license FROM resource r JOIN version v ON r.id=v.resource_id WHERE r.name=? AND v.sha=?",(name,pin["sha"])).fetchone()
        if existing:
            rid=existing[0]
            status="already-registered"
        else:
            rid=service.register(token,name,category,pin["sha"],license_id)
            status="registered"
        result.append(dict(id=rid,name=name,sha=pin["sha"],status=status,review_status=service.governance.status(rid,pin["sha"]),audit="docs/research/pinned-source-audit.md"))
    return result
