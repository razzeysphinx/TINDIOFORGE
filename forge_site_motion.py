"""First-party Canvas website component, with no user-supplied executable code."""
from html import escape
from pathlib import Path
import json,math,re,hashlib,base64,binascii,struct
MODES={"exploded-view","before-after-hero","liquid-distortion","venom-button","spiral-gallery","particle-portrait","image-accordion","ascii-animation","3d-parallax","dither-explosion","shader-ripple","shader-mosaic","textured-cube","product-carousel-3d","obj-mesh-viewer","gltf-mesh-viewer"}
MODEL_MODES={"obj-mesh-viewer","gltf-mesh-viewer"}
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
    return normalize_mesh(vertices,faces)

def normalize_mesh(vertices,faces):
    if not 3<=len(vertices)<=128 or not 1<=len(faces)<=256 or any(len(v)!=3 or any(not math.isfinite(x) or abs(x)>100000 for x in v) for v in vertices):
        raise ValueError("Mesh geometry out of bounds")
    if any(len(face)!=3 or len(set(face))!=3 or any(type(i) is not int or not 0<=i<len(vertices) for i in face) for face in faces):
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

def unique_fields(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate model field")
        result[key]=value
    return result

def model_json(raw):
    def bad_constant(value):
        raise ValueError("Nonfinite JSON number")
    try:
        return json.loads(raw.decode("utf-8"),object_pairs_hook=unique_fields,parse_constant=bad_constant)
    except (UnicodeError,RecursionError,OverflowError) as exc:
        raise ValueError("Invalid model JSON") from exc

def decode_model(value):
    if not isinstance(value,str) or not 1<=len(value)<=6668 or not value.isascii():
        raise ValueError("Invalid encoded model")
    try:
        raw=base64.b64decode(value,validate=True)
    except binascii.Error as exc:
        raise ValueError("Invalid encoded model") from exc
    if not 1<=len(raw)<=5000:
        raise ValueError("Model file exceeds 5000 bytes")
    return raw

def parse_gltf(raw,kind):
    """Single identity node, indexed POSITION-only TRIANGLES, embedded bytes.
    Reject unsupported features rather than silently misrendering them."""
    def obj(value,required,optional=()):
        if not isinstance(value,dict) or not set(required)<=set(value)<=set(required)|set(optional):
            raise ValueError("Unsupported glTF object fields")
        return value
    def array(value,count):
        if not isinstance(value,list) or len(value)!=count:
            raise ValueError("Unsupported glTF array size")
        return value
    def integer(value,low,high):
        if type(value) is not int or not low<=value<=high:
            raise ValueError("Invalid glTF integer")
        return value
    if not isinstance(raw,bytes) or not 1<=len(raw)<=5000:
        raise ValueError("Invalid model file size")
    binary=None
    if kind=="glb":
        if len(raw)<28 or struct.unpack_from("<4sII",raw)!=(b"glTF",2,len(raw)):
            raise ValueError("Invalid GLB header")
        n,tag=struct.unpack_from("<II",raw,12)
        if tag!=0x4e4f534a or n%4 or n<4 or 20+n+8>len(raw):
            raise ValueError("Invalid GLB JSON chunk")
        doc=model_json(raw[20:20+n])
        size,tag=struct.unpack_from("<II",raw,20+n)
        if tag!=0x004e4942 or size%4 or 28+n+size!=len(raw):
            raise ValueError("Expected exactly one GLB BIN chunk")
        binary=raw[28+n:]
    elif kind=="gltf":
        doc=model_json(raw)
    else:
        raise ValueError("Unsupported model format")
    obj(doc,("asset","buffers","bufferViews","accessors","meshes","nodes","scenes","scene"))
    asset=obj(doc["asset"],("version",),("generator","copyright"))
    if asset["version"]!="2.0" or any(not isinstance(v,str) for v in asset.values()):
        raise ValueError("glTF 2.0 required")
    integer(doc["scene"],0,0)
    scene=obj(array(doc["scenes"],1)[0],("nodes",),("name",))
    integer(array(scene["nodes"],1)[0],0,0)
    node=obj(array(doc["nodes"],1)[0],("mesh",),("name",))
    integer(node["mesh"],0,0)
    mesh=obj(array(doc["meshes"],1)[0],("primitives",),("name",))
    primitive=obj(array(mesh["primitives"],1)[0],("attributes","indices"),("mode",))
    integer(primitive.get("mode",4),4,4)
    pos=integer(obj(primitive["attributes"],("POSITION",))["POSITION"],0,1)
    idx=integer(primitive["indices"],0,1)
    if pos==idx:
        raise ValueError("Distinct position and index accessors required")
    buffer=obj(array(doc["buffers"],1)[0],("byteLength",),("uri",) if kind=="gltf" else ())
    size=integer(buffer["byteLength"],1,5000)
    if kind=="gltf":
        uri=buffer.get("uri")
        prefix="data:application/octet-stream;base64,"
        if not isinstance(uri,str) or not uri.startswith(prefix):
            raise ValueError("Only embedded binary data URI supported")
        binary=decode_model(uri[len(prefix):])
        if len(binary)!=size:
            raise ValueError("glTF buffer length mismatch")
    elif len(binary)-size not in range(4) or any(binary[size:]):
        raise ValueError("Invalid GLB buffer padding")
    binary=binary[:size]
    views=array(doc["bufferViews"],2)
    accessors=array(doc["accessors"],2)
    ranges=[]
    def read(which,position):
        a=obj(accessors[which],("bufferView","componentType","count","type"),("byteOffset","min","max"))
        view_id=integer(a["bufferView"],0,1)
        v=obj(views[view_id],("buffer","byteLength"),("byteOffset","target"))
        integer(v["buffer"],0,0)
        if "target" in v:
            integer(v["target"],34962 if position else 34963,34962 if position else 34963)
        if position:
            integer(a["componentType"],5126,5126)
            if a["type"]!="VEC3":
                raise ValueError("Float VEC3 positions required")
            fmt,unit,count="<fff",12,integer(a["count"],3,128)
            alignment=4
        else:
            component=integer(a["componentType"],5121,5125)
            if component not in {5121,5123,5125} or a["type"]!="SCALAR":
                raise ValueError("Unsigned scalar indices required")
            fmt,unit={5121:("<B",1),5123:("<H",2),5125:("<I",4)}[component]
            count=integer(a["count"],3,768)
            alignment=unit
            if count%3:
                raise ValueError("Triangle indices required")
        offset=integer(v.get("byteOffset",0),0,size)
        length=integer(v["byteLength"],1,size)
        within=integer(a.get("byteOffset",0),0,length)
        if offset+length>size or within+unit*count>length or offset%alignment or within%alignment:
            raise ValueError("glTF buffer range invalid")
        ranges.append((offset,offset+length,view_id))
        return [struct.unpack_from(fmt,binary,offset+within+i*unit) for i in range(count)]
    vertices=read(pos,True)
    indices=read(idx,False)
    (a,b,i),(c,d,j)=ranges
    if i==j or max(a,c)<min(b,d):
        raise ValueError("Overlapping glTF buffer views")
    faces=[[indices[k+n][0] for n in range(3)] for k in range(0,len(indices),3)]
    return normalize_mesh(vertices,faces)

def parse_model(config):
    return parse_obj(config["obj"]) if config["mode"]=="obj-mesh-viewer" else parse_gltf(decode_model(config["model"]),config["format"])

MODEL_COLORS=("teal","slate","sand","rose")
MODEL_LIGHTS=("front","side","top")
DEFAULT_APPEARANCE={"color":"teal","light":"front","ambient":40}
def model_appearance(value):
    if not isinstance(value,dict) or set(value)!=set(DEFAULT_APPEARANCE) or value["color"] not in MODEL_COLORS or value["light"] not in MODEL_LIGHTS or type(value["ambient"]) is not int or not 20<=value["ambient"]<=80:
        raise ValueError("Invalid model appearance")
    return dict(value)

def normalize(config):
    if not isinstance(config,dict) or not isinstance(config.get("mode"),str) or config["mode"] not in MODES:
        raise ValueError("Invalid Canvas effect")
    model=config["mode"] in MODEL_MODES
    required={"mode","title","asset_ids","intensity","progress","duration"}|(({"obj"} if config["mode"]=="obj-mesh-viewer" else {"model","format"})|{"description","authorized"} if model else set())
    if not required<=set(config)<=required|({"appearance"} if model else set()):
        raise ValueError("Invalid Canvas effect")
    title,ids=config["title"],config["asset_ids"]
    if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(ids,list) or not (len(ids)==0 if model else 1<=len(ids)<=4) or any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid Canvas images or title")
    if model:
        if config["authorized"] is not True or not isinstance(config["description"],str) or not 1<=len(config["description"].strip())<=300:
            raise ValueError("Model rights and description required")
        parse_model(config)
        if "appearance" in config:
            model_appearance(config["appearance"])
    if config["mode"] in {"before-after-hero","3d-parallax","product-carousel-3d"} and len(ids)<2:
        raise ValueError("Choose at least two images")
    for key,low,high in (("intensity",0,100),("progress",0,100),("duration",200,5000)):
        if type(config[key]) is not int or not low<=config[key]<=high:
            raise ValueError("Invalid Canvas control")
    return dict(config)
def render(media,token,config):
    c=normalize(config)
    if c["mode"] in MODEL_MODES:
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
    mesh=parse_model(c)
    data=escape(json.dumps(mesh,separators=(",",":")),quote=True)
    appearance=model_appearance(c.get("appearance",DEFAULT_APPEARANCE))
    def select(key,label,options):
        return '<label>'+label+' <select data-motion-control="'+key+'">'+ "".join('<option value="'+name+'"'+(" selected" if name==appearance[key] else "")+'>'+name.title()+'</option>' for name in options)+'</select></label>'
    styling=select("color","Model surface color",MODEL_COLORS)+select("light","Model light direction",MODEL_LIGHTS)+'<label>Ambient light <input type="range" data-motion-control="ambient" min="20" max="80" value="'+str(appearance["ambient"])+'"></label>'
    summary=str(len(mesh["vertices"]))+" vertices, "+str(len(mesh["faces"]))+" triangular faces."
    html='<section class="forge-site-motion" data-effect="'+c["mode"]+'" data-duration="'+str(c["duration"])+'" data-mesh="'+data+'"><h2>'+escape(c["title"])+'</h2><p>'+escape(c["description"])+'</p><p>'+summary+'</p><div data-motion-control="interactive" hidden><label>Effect progress <input type="range" data-motion-control="progress" min="0" max="100" value="'+str(c["progress"])+'"></label><label>Effect intensity <input type="range" data-motion-control="intensity" min="0" max="100" value="'+str(c["intensity"])+'"></label><label>Viewer zoom <input type="range" data-motion-control="zoom" min="70" max="130" value="100"></label>'+styling+'<label><input type="checkbox" data-motion-control="reduced"> Reduce motion</label><button type="button" data-motion-control="play">Play effect once</button><button type="button" data-motion-control="pause">Pause effect</button><canvas data-motion-control="stage" width="800" height="450" role="img" aria-label="Interactive mesh viewer">Model description above.</canvas></div><p data-motion-control="effect-description" role="status"></p></section>'
    metadata={"mode":c["mode"],"title":c["title"],"runtime":"original bounded WebGL depth-tested mesh renderer with Canvas perspective fallback","vertices":len(mesh["vertices"]),"triangles":len(mesh["faces"]),"digest":hashlib.sha256(c["obj"].encode("ascii") if c["mode"]=="obj-mesh-viewer" else decode_model(c["model"])).hexdigest(),"format":"obj" if c["mode"]=="obj-mesh-viewer" else c["format"],"appearance":appearance,"rights":"User attested authorization; not independently verified","settings":{k:c[k] for k in ("intensity","progress","duration")}}
    return html,CSS,metadata

CSS=".forge-site-motion canvas{display:block;width:100%;height:auto;background:#101c21}.forge-site-motion [hidden]{display:none!important}.forge-motion-source{display:flex;flex-wrap:wrap;gap:1rem}.forge-motion-source figure{margin:0;min-width:0;max-width:100%}.forge-motion-source img{display:block;max-width:100%;height:auto}.forge-site-motion input[type=range]{width:100%}"
