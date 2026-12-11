"""Deterministic, explainable recommendations. No model calls or paid services."""
from forge_generate import BLUEPRINTS
from forge_industries import profile
from forge_templates import catalog
from forge_upstream import Upstream


COMMON={"ui","layout","accessibility","accessibility example","navigation","card","design"}

def recommend(service,token,industry):
    service.auth.identity(token)
    if industry not in BLUEPRINTS:
        raise ValueError("Unknown industry")
    label,info,color=BLUEPRINTS[industry]
    categories=set(profile(industry)["categories"])
    rows=Upstream(service).list(token)
    choices=[]
    for item in rows:
        category,license_id=service.registry.db.execute("SELECT category,license FROM resource JOIN version ON resource.id=version.resource_id WHERE resource.id=? AND sha=?",(item["resource_id"],item["sha"])).fetchone()
        category=category.strip().lower()
        if license_id not in {"MIT","CC0-1.0"} or category not in categories|COMMON:
            continue
        score=2 if category in categories else 1
        choices.append(dict(id=item["id"],path=item["path"],sha=item["sha"],score=score,reason="Industry match" if score==2 else "General static component"))
    choices.sort(key=lambda x:(-x["score"],x["id"]))
    return {"industry":industry,"accent":color,"sections":["catalog","information","request"],"catalog_label":label,"information_label":info,"components":choices[:5],"layout":"editorial" if profile(industry)["module"]=="inquiry" else "grid","business_module":profile(industry)["module"],"method":"Rule-based; verify visual suitability manually"}
