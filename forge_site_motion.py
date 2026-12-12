"""First-party Canvas website component, with no user-supplied executable code."""
from html import escape
from pathlib import Path
MODES={"exploded-view","before-after-hero","liquid-distortion","venom-button","spiral-gallery","particle-portrait","image-accordion","ascii-animation","3d-parallax","dither-explosion","shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"}
SCRIPT="forge-site-motion.js"
TAG='<script src="forge-site-motion.js" defer></script>'
def runtime():
    return Path(__file__).with_name("forge_site_motion.js").read_text(encoding="utf-8")
def normalize(config):
    if not isinstance(config,dict) or set(config)!={"mode","title","asset_ids","intensity","progress","duration"} or not isinstance(config["mode"],str) or config["mode"] not in MODES:
        raise ValueError("Invalid Canvas effect")
    title,ids=config["title"],config["asset_ids"]
    if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(ids,list) or not 1<=len(ids)<=4 or any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid Canvas images or title")
    if config["mode"] in {"before-after-hero","3d-parallax","product-carousel-3d"} and len(ids)<2:
        raise ValueError("Choose at least two images")
    for key,low,high in (("intensity",0,100),("progress",0,100),("duration",200,5000)):
        if type(config[key]) is not int or not low<=config[key]<=high:
            raise ValueError("Invalid Canvas control")
    return dict(config)
def render(media,token,config):
    c=normalize(config)
    assets=[media.get(token,i) for i in c["asset_ids"]]
    originals="".join('<figure><img src="data:image/png;base64,'+a["png"]+'" alt="'+escape(a["alt"],quote=True)+'" width="'+str(a["width"])+'" height="'+str(a["height"])+'"><figcaption>'+escape(a["name"])+'</figcaption></figure>' for a in assets)
    def control(key,label,kind,value,extra=""):
        return '<label>'+label+' <input data-motion-control="'+key+'" type="'+kind+'" value="'+str(value)+'" '+extra+'></label>'
    controls=control("progress","Effect progress","range",c["progress"],'min="0" max="100"')+control("intensity","Effect intensity","range",c["intensity"],'min="0" max="100"')
    controls+='<label>Image panel <select data-motion-control="panel">'+"".join('<option value="'+str(i)+'">'+escape(a["name"])+'</option>' for i,a in enumerate(assets))+'</select></label><label><input type="checkbox" data-motion-control="reduced"> Reduce motion</label><button type="button" data-motion-control="play">Play effect once</button><button type="button" data-motion-control="pause">Pause effect</button>'
    if c["mode"]=="product-carousel-3d":
        controls+='<button type="button" data-motion-control="previous">Previous product image</button><button type="button" data-motion-control="next">Next product image</button>'+control("zoom","Viewer zoom","range",100,\'min="70" max="130"\')
    html='<section class="forge-site-motion" data-effect="'+c["mode"]+'" data-duration="'+str(c["duration"])+'"><h2>'+escape(c["title"])+'</h2><p>Interactive Canvas study runs in the exported website. Source images remain available below.</p><div data-motion-control="interactive" hidden>'+controls+'<canvas data-motion-control="stage" width="800" height="450" role="img" aria-label="Image motion study">Source images follow.</canvas></div><p data-motion-control="effect-description" role="status"></p><div class="forge-motion-source">'+originals+'</div></section>'
    metadata={"mode":c["mode"],"title":c["title"],"runtime":"original first-party WebGL shader with Canvas 2D fallback" if c["mode"] in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"} else "original first-party Canvas JavaScript","assets":[{k:a[k] for k in ("name","alt","digest","width","height")} for a in assets],"settings":{k:c[k] for k in ("intensity","progress","duration")}}
    return html,CSS,metadata
CSS=".forge-site-motion canvas{display:block;width:100%;height:auto;background:#101c21}.forge-site-motion [hidden]{display:none!important}.forge-motion-source{display:flex;flex-wrap:wrap;gap:1rem}.forge-motion-source figure{margin:0;min-width:0;max-width:100%}.forge-motion-source img{display:block;max-width:100%;height:auto}.forge-site-motion input[type=range]{width:100%}"
