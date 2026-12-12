"""Deterministic, explainable recommendations. No model calls or paid services."""
from forge_generate import BLUEPRINTS
from forge_industries import profile
from forge_templates import catalog
from forge_upstream import Upstream
from forge_compatibility import fragment_status
from forge_starters import get as starter
from forge_components import COMPONENTS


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
        status=fragment_status(service,token,item)
        if status["security"]["status"]=="advisories-found" or status["security"].get("stale") or status["security"].get("latest_scan",{}).get("matches_so_far",0):
            continue
        score=4 if category in categories else 2
        reason="Industry match" if category in categories else "General static component"
        if status["active"]:
            score+=1
            reason+="; active approved pin"
        choices.append(dict(id=item["id"],path=item["path"],sha=item["sha"],score=score,reason=reason,security=status["security"]["status"]))
    choices.sort(key=lambda x:(-x["score"],x["id"]))
    recipe=starter(industry)
    original=[dict(row,reason=COMPONENTS[row["id"]][1]) for row in recipe["suggested_components"]]
    return {"industry":industry,"first_party_components":original,"required_business_information":recipe["required_business_information"],"starter_layout":recipe["layout"],"starter_design":recipe["design"],"accent":color,"sections":["catalog","information","request"],"catalog_label":label,"information_label":info,"components":choices[:5],"layout":"editorial" if profile(industry)["module"]=="inquiry" else "grid","business_module":profile(industry)["module"],"method":"Rule-based; verify visual suitability manually"}
