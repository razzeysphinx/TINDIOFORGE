"""Assemble only reviewed, currently approved static fragments into independent exports."""
import io
import json
import zipfile
from html import escape
from forge_generate import generate,build_with_extras
from forge_upstream import Upstream
from forge_quality import audit
from forge_manifest import finalize
from forge_media import Media
from forge_site_motion import render as render_lab,runtime,SCRIPT,TAG

def assemble(service,token,brief):
    service.auth.identity(token)
    data=dict(brief)
    ids=data.pop("fragment_ids",[])
    media=data.pop("media",None)
    lab=data.pop("canvas_motion",None)
    if not isinstance(ids,list) or len(ids)>5 or any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid component selection")
    if not ids and media is None and lab is None:
        return generate(**data)
    upstream=Upstream(service)
    attribution=[]
    blocks={}
    license_files={}
    media_css=""
    metadata=None
    for i in ids:
        fragment=upstream.get(token,i)
        if fragment["license_id"] not in {"MIT","CC0-1.0"}:
            raise PermissionError("This license is preview-only pending export review")
        source=fragment["resource"]+" / "+fragment["path"]+" @ "+fragment["sha"]
        blocks["fragment:"+str(i)]='<section aria-label="Imported component">'+fragment["rendered"].replace("<h1>","<h2>").replace("</h1>","</h2>")+'<p><small>Source: '+escape(source)+'</small></p></section>'
        license_files["licenses/"+str(i)+".txt"]=fragment["license_text"]
        attribution.append({k:fragment[k] for k in ("resource","path","sha","digest","license_id")})
    if media is not None:
        markup,media_css,metadata=Media(service).render(token,media)
        blocks["media"]=markup
    lab_meta=None
    if lab is not None:
        markup,css,lab_meta=render_lab(Media(service),token,lab)
        blocks["canvas-motion"]=markup
        media_css+=css
    result=build_with_extras(data,blocks,media_css)
    if lab_meta is not None:
        result[SCRIPT]=runtime()
        result["index.html"]=result["index.html"].replace("</body>",TAG+"</body>")
        result["CANVAS_MOTION.json"]=json.dumps(lab_meta,indent=2,ensure_ascii=False)
    result.update(license_files)
    if metadata is not None:
        result["MEDIA.json"]=json.dumps(metadata,indent=2,ensure_ascii=False)
        result["DESIGN.md"]+="\nUser-authorized local PNG effect: "+metadata["mode"]+". No external media dependencies.\n"
    result["THIRD_PARTY.json"]=json.dumps(attribution,indent=2)
    if attribution:
        result["DESIGN.md"]+="Imported static fragments adapted to original styling; see THIRD_PARTY.json and licenses/.\n"
    project=json.loads(result["project.json"])
    project["imported_components"]=attribution
    if lab_meta is not None:
        project["canvas_motion"]=lab_meta
    result["project.json"]=json.dumps(project,indent=2,ensure_ascii=False)
    result["QUALITY.json"]=json.dumps(audit(result),indent=2)
    return finalize(result,attribution)

def export_assembled(service,token,brief):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as archive:
        for name,content in assemble(service,token,brief).items():
            archive.writestr(name,content)
    return out.getvalue()
