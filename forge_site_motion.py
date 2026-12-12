"""First-party Canvas website component, with no user-supplied executable code."""
from html import escape
from pathlib import Path
import json,math,re,hashlib
MODES={"exploded-view","before-after-hero","liquid-distortion","venom-button","spiral-gallery","particle-portrait","image-accordion","ascii-animation","3d-parallax","dither-explosion","shader-ripple","shader-mosaic","textured-cube","product-carousel-3d","obj-mesh-viewer"}
SCRIPT="forge-site-motion.js"
TAG='<script src="forge-site-motion.js" defer></script>'
def runtime():
    return Path(__file__).with_name("forge_site_motion.js").read_text(encoding="utf-8")
# Restricted OBJ subset: no file references, material libraries, normals, UVs,
# polygons, negative indices or free-form surfaces. Never execute input.
NUMBER=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,2})?")
def parse_obj(source):
    if not isinstance(source,str) or not 1<=len(source)<=5000 or not source.isascii():
        raise ValueError("OBJ text must be 1–5000 ASCII characters")
    vertices=[]
    faces=[]
    for line in source.splitlines():
        parts=line.strip().split()
        if not parts or parts[0].startswith("#"):
            continue
        if parts[0]=="v" and len(parts)==4 and len(vertices)<128:
            if any(len(v)>32 or not NUMBER.fullmatch(v) for v in parts[1:]):
                raise ValueError("Invalid OBJ coordinate")
            point=[float(v) for v in parts[1:]]
            if any(not math.isfinite(v) or abs(v)>100000 for v in point):
                raise ValueError("OBJ coordinate out of bounds")
            vertices.append(point)
        elif parts[0]=="f" and len(parts)==4 and len(faces)<256:
            if any(not re.fullmatch(r"[1-9][0-9]{0,2}",v) for v in parts[1:]):
                raise ValueError("Only positive triangular OBJ face indices are supported")
            face=[int(v)-1 for v in parts[1:]]
            if len(set(face))!=3:
                raise ValueError("Degenerate OBJ face")
            faces.append(face)
        else:
            raise ValueError("Unsupported OBJ statement or geometry limit")
    if len(vertices)<3 or not faces or any(i>=len(vertices) for face in faces for i in face):
        raise ValueError("Invalid OBJ mesh")
    used=sorted({i for face in faces for i in face})
    if len(used)!=len(vertices):
        raise ValueError("Unused OBJ vertices")
    center=[(min(v[a] for v in vertices)+max(v[a] for v in vertices))/2 for a in range(3)]
    scale=max(abs(v[a]-center[a]) for v in vertices for a in range(3))
    if scale<1e-9:
        raise ValueError("Degenerate OBJ mesh")
    points=[[round((v[a]-center[a])/scale,7) for a in range(3)] for v in vertices]
    for i,j,k in faces:
        u=[points[j][a]-points[i][a] for a in range(3)]
        v=[points[k][a]-points[i][a] for a in range(3)]
        cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
        if sum(x*x for x in cross)<1e-16:
            raise ValueError("Degenerate OBJ triangle")
    return {"vertices":points,"faces":faces}

def normalize(config):
    if not isinstance(config,dict) or not isinstance(config.get("mode"),str) or config["mode"] not in MODES:
        raise ValueError("Invalid Canvas effect")
    model=config["mode"]=="obj-mesh-viewer"
    required={"mode","title","asset_ids","intensity","progress","duration"}|({"obj","description","authorized"} if model else set())
    if set(config)!=required:
        raise ValueError("Invalid Canvas effect")
    title,ids=config["title"],config["asset_ids"]
    if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(ids,list) or not (len(ids)==0 if model else 1<=len(ids)<=4) or any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid Canvas images or title")
    if model:
        if config["authorized"] is not True or not isinstance(config["description"],str) or not 1<=len(config["description"].strip())<=300:
            raise ValueError("Model rights and description required")
        parse_obj(config["obj"])
    if config["mode"] in {"before-after-hero","3d-parallax","product-carousel-3d"} and len(ids)<2:
        raise ValueError("Choose at least two images")
    for key,low,high in (("intensity",0,100),("progress",0,100),("duration",200,5000)):
        if type(config[key]) is not int or not low<=config[key]<=high:
            raise ValueError("Invalid Canvas control")
    return dict(config)
def render(media,token,config):
    c=normalize(config)
    if c["mode"]=="obj-mesh-viewer":
        return render_model(c)
    assets=[media.get(token,i) for i in c["asset_ids"]]
    originals="".join('<figure><img src="data:image/png;base64,'+a["png"]+'" alt="'+escape(a["alt"],quote=True)+'" width="'+str(a["width"])+'" height="'+str(a["height"])+'"><figcaption>'+escape(a["name"])+'</figcaption></figure>' for a in assets)
    def control(key,label,kind,value,extra=""):
        return '<label>'+label+' <input data-motion-control="'+key+'" type="'+kind+'" value="'+str(value)+'" '+extra+'></label>'
    controls=control("progress","Effect progress","range",c["progress"],'min="0" max="100"')+control("intensity","Effect intensity","range",c["intensity"],'min="0" max="100"')
    controls+='<label>Image panel <select data-motion-control="panel">'+"".join('<option value="'+str(i)+'">'+escape(a["name"])+'</option>' for i,a in enumerate(assets))+'</select></label><label><input type="checkbox" data-motion-control="reduced"> Reduce motion</label><button type="button" data-motion-control="play">Play effect once</button><button type="button" data-motion-control="pause">Pause effect</button>'
    if c["mode"]=="product-carousel-3d":
        controls+='<button type="button" data-motion-control="previous">Previous product image</button><button type="button" data-motion-control="next">Next product image</button>'+control("zoom","Viewer zoom","range",100,'min="70" max="130"')
    html='<section class="forge-site-motion" data-effect="'+c["mode"]+'" data-duration="'+str(c["duration"])+'"><h2>'+escape(c["title"])+'</h2><p>Interactive Canvas study runs in the exported website. Source images remain available below.</p><div data-motion-control="interactive" hidden>'+controls+'<canvas data-motion-control="stage" width="800" height="450" role="img" aria-label="Image motion study">Source images follow.</canvas></div><p data-motion-control="effect-description" role="status"></p><div class="forge-motion-source">'+originals+'</div></section>'
    metadata={"mode":c["mode"],"title":c["title"],"runtime":"original first-party WebGL shader with Canvas 2D fallback" if c["mode"] in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"} else "original first-party Canvas JavaScript","assets":[{k:a[k] for k in ("name","alt","digest","width","height")} for a in assets],"settings":{k:c[k] for k in ("intensity","progress","duration")}}
    return html,CSS,metadata
def render_model(c):
    mesh=parse_obj(c["obj"])
    data=escape(json.dumps(mesh,separators=(",",":")),quote=True)
    summary=str(len(mesh["vertices"]))+" vertices, "+str(len(mesh["faces"]))+" triangular faces."
    html='<section class="forge-site-motion" data-effect="obj-mesh-viewer" data-duration="'+str(c["duration"])+'" data-mesh="'+data+'"><h2>'+escape(c["title"])+'</h2><p>'+escape(c["description"])+'</p><p>'+summary+'</p><div data-motion-control="interactive" hidden><label>Effect progress <input type="range" data-motion-control="progress" min="0" max="100" value="'+str(c["progress"])+'"></label><label>Effect intensity <input type="range" data-motion-control="intensity" min="0" max="100" value="'+str(c["intensity"])+'"></label><label>Viewer zoom <input type="range" data-motion-control="zoom" min="70" max="130" value="100"></label><label><input type="checkbox" data-motion-control="reduced"> Reduce motion</label><button type="button" data-motion-control="play">Play effect once</button><button type="button" data-motion-control="pause">Pause effect</button><canvas data-motion-control="stage" width="800" height="450" role="img" aria-label="Interactive mesh viewer">Model description above.</canvas></div><p data-motion-control="effect-description" role="status"></p></section>'
    metadata={"mode":c["mode"],"title":c["title"],"runtime":"original bounded WebGL depth-tested mesh renderer with Canvas perspective fallback","vertices":len(mesh["vertices"]),"triangles":len(mesh["faces"]),"digest":hashlib.sha256(c["obj"].encode("ascii")).hexdigest(),"rights":"User attested authorization; not independently verified","settings":{k:c[k] for k in ("intensity","progress","duration")}}
    return html,CSS,metadata

CSS=".forge-site-motion canvas{display:block;width:100%;height:auto;background:#101c21}.forge-site-motion [hidden]{display:none!important}.forge-motion-source{display:flex;flex-wrap:wrap;gap:1rem}.forge-motion-source figure{margin:0;min-width:0;max-width:100%}.forge-motion-source img{display:block;max-width:100%;height:auto}.forge-site-motion input[type=range]{width:100%}"
