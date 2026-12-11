"""First-party, dependency-free interactive CSS effect studies.

These are lightweight geometric implementations, not WebGL/photographic
production effects. All motion is opt-in, bounded, and reduced-motion aware.
"""
from html import escape
import math
import re
import json

EFFECTS={
 "exploded-view":("Exploded view","Three separated geometric layers; useful for explaining assemblies."),
 "before-after-hero":("Before/after hero","Toggle between two original visual treatments; replace demo content in client work."),
 "liquid-distortion":("Liquid distortion","Animated CSS shape morph, not a real image displacement shader."),
 "venom-button":("Venom button","Organic outline and color morph on hover or keyboard focus."),
 "spiral-gallery":("Spiral gallery","Geometric cards arranged along a spiral; toggle their radial arrangement."),
 "particle-portrait":("Particle portrait","Original abstract face made of CSS dots, not photographic image sampling."),
 "image-accordion":("Image accordion","Expandable color panels with native disclosure controls; no external images."),
 "ascii-animation":("ASCII animation","Two original text-art frames alternating at a bounded speed."),
 "3d-parallax":("3D parallax","Layered CSS perspective tilt; focus and hover activate depth."),
 "dither-explosion":("Dither explosion","Ordered pixel grid disperses into a geometric pattern."),
}
DEFAULT={"effect":"exploded-view","color":"#16a34a","duration":700,"intensity":50,"reduced":False}
def catalog():
    return [dict(id=k,name=v[0],description=v[1],implementation="Original CSS study",dependencies=[],fallback="Static composition when reduced motion is enabled",cost="No external service",intensity_adjustable=k in {"exploded-view","liquid-distortion","venom-button","particle-portrait","3d-parallax","dither-explosion"}) for k,v in EFFECTS.items()]

def normalize(config=None):
    if not isinstance(config,dict) or set(config)-set(DEFAULT):
        raise ValueError("Invalid effect configuration")
    c={**DEFAULT,**config}
    if c["effect"] not in EFFECTS or not isinstance(c["color"],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",c["color"]):
        raise ValueError("Invalid effect or color")
    if type(c["duration"]) is not int or not 200<=c["duration"]<=3000 or type(c["intensity"]) is not int or not 0<=c["intensity"]<=100 or type(c["reduced"]) is not bool:
        raise ValueError("Invalid motion settings")
    return c

def luminance(color):
    channels=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    values=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return sum(a*b for a,b in zip(values,(.2126,.7152,.0722)))

def render(config):
    c=normalize(config)
    key=c["effect"]
    title,description=EFFECTS[key]
    # Only known markup and numerically validated variables reach the CSS.
    prefix=".forge-effect-"+key
    ink="#101c21" if (luminance(c["color"])+.05)/(luminance("#101c21")+.05)>=4.5 else "#ffffff"
    stage_ink=c["color"] if (luminance(c["color"])+.05)/(luminance("#101c21")+.05)>=4.5 else "#f2faf7"
    css=prefix+"{--fx-ink:"+ink+";--fx-stage-ink:"+stage_ink+";--fx-scale:"+str(1+c["intensity"]*.006)+";--fx-spread:"+str(1+c["intensity"]*.012)+";--fx-angle:"+str(round(c["intensity"]*.6))+"deg;--fx-color:"+c["color"]+";--fx-time:"+str(c["duration"])+"ms;--fx-distance:"+str(round(c["intensity"]*.65))+"px;--fx-intensity:"+str(c["intensity"]/100)+";overflow:hidden;background:#101c21;color:#f2faf7;border:1px solid #52665a;padding:1.25rem;border-radius:.75rem;margin:1rem 0}"+prefix+" .fx-stage{position:relative;min-height:230px;display:grid;place-items:center;isolation:isolate;overflow:hidden}"+prefix+" .fx-stage *{box-sizing:border-box}"+prefix+" .fx-toggle{display:block;margin:.5rem 0}"+prefix+" .fx-stage span{display:block}"+prefix+" .fx-stage :focus-visible{outline:3px solid white;outline-offset:4px}"+prefix+" .fx-toggle input{width:1.2rem;height:1.2rem;vertical-align:middle}"+prefix+" summary{cursor:pointer;color:white}"+prefix+" .fx-layer{width:110px;height:60px;background:var(--fx-color);border:2px solid #fff8;position:absolute}"
    toggle='<label class="fx-toggle"><input type="checkbox"> Activate effect</label>'
    extra=""
    if key=="exploded-view":
        markup=''.join('<span class="fx-layer fx-l'+str(i)+'"></span>' for i in range(3))
        extra=prefix+" .fx-l0{transform:translateY(-18px) rotate(-15deg);opacity:.8}"+prefix+" .fx-l1{opacity:.7}"+prefix+" .fx-l2{transform:translateY(18px) rotate(15deg);opacity:.5}"
        extra+=prefix+":has(input:checked) .fx-l0{transform:translateY(calc(-1 * var(--fx-distance))) rotate(-22deg)}"+prefix+":has(input:checked) .fx-l2{transform:translateY(var(--fx-distance)) rotate(22deg)}"
    elif key=="before-after-hero":
        markup='<div class="fx-compare"><span>Before · warm</span><span class="fx-after">After · refined</span></div>'
        extra=prefix+" .fx-compare{width:90%;height:180px;background:#713f12;position:relative;display:grid;place-items:center;font-size:1.3rem;font-weight:bold}"+prefix+" .fx-after{position:absolute;inset:0;background:var(--fx-color);color:var(--fx-ink);display:grid!important;place-items:center;clip-path:inset(0 100% 0 0)}"+prefix+":has(input:checked) .fx-after{clip-path:inset(0)}"
    elif key=="liquid-distortion":
        markup='<span class="fx-liquid"></span>'
        extra=prefix+" .fx-liquid{width:150px;height:150px;background:var(--fx-color);border-radius:40% 60% 65% 35%/45% 35% 65% 55%;transform:rotate(-12deg)}"+prefix+":has(input:checked) .fx-liquid{border-radius:65% 35% 25% 75%/30% 70% 30% 70%;transform:rotate(var(--fx-angle)) scale(var(--fx-scale))}"
    elif key=="venom-button":
        toggle=""
        markup='<button type="button" class="fx-venom" aria-label="Venom button motion demonstration">Hover or focus</button>'
        extra=prefix+" .fx-venom{background:var(--fx-color);color:var(--fx-ink);border:2px solid white;padding:1rem 2rem;border-radius:50px;font-weight:bold}"+prefix+" .fx-venom:is(:hover,:focus-visible){border-radius:22% 78% 31% 69%/70% 30% 70% 30%;transform:scale(var(--fx-scale)) rotate(-3deg);box-shadow:0 0 0 8px #ffffff22}"
    elif key=="spiral-gallery":
        markup="".join('<span class="fx-card fx-c'+str(i)+'">'+str(i+1)+'</span>' for i in range(8))
        extra=prefix+" .fx-card{position:absolute;width:42px;height:52px;display:grid;place-items:center;background:var(--fx-color);color:var(--fx-ink);border:1px solid #fff;left:calc(50% - 21px);top:calc(50% - 26px)}"
        for i in range(8):
            a=i*math.pi/3;r=12+i*10
            x=round(math.cos(a)*r);y=round(math.sin(a)*r)
            extra+=prefix+" .fx-c"+str(i)+"{transform:translate("+str(x)+"px,"+str(y)+"px) rotate("+str(i*15)+"deg)}"+prefix+":has(input:checked) .fx-c"+str(i)+"{transform:translate("+str(-y)+"px,"+str(x)+"px) rotate("+str(i*15+90)+"deg)}"
    elif key=="particle-portrait":
        points=[]
        for y in range(13):
            for x in range(13):
                if ((x-6)/5.4)**2+((y-6)/6)**2<1 and not (y in (4,5) and x in (3,4,8,9)) and not (y==9 and 4<=x<=8):
                    points.append((x,y))
        markup="".join('<span class="fx-dot fx-p'+str(i)+'"></span>' for i in range(len(points)))
        extra=prefix+" .fx-dot{position:absolute;width:8px;height:8px;border-radius:50%;background:var(--fx-color);left:calc(50% - 4px);top:calc(50% - 4px)}"
        for i,(x,y) in enumerate(points):
            a=(x-6)*11;b=(y-6)*11
            extra+=prefix+" .fx-p"+str(i)+"{transform:translate("+str(a)+"px,"+str(b)+"px)}"+prefix+":has(input:checked) .fx-p"+str(i)+"{transform:translate(calc("+str(a)+"px * var(--fx-spread)),calc("+str(b)+"px * 1.35));opacity:.7}"
    elif key=="image-accordion":
        toggle=""
        markup='<div class="fx-accordion">'+''.join('<details><summary>'+name+'</summary><p>'+text+'</p></details>' for name,text in (("Forest","Emerald color study"),("Ocean","Blue color study"),("Sunset","Amber color study")))+'</div>'
        extra=prefix+" .fx-accordion{display:flex;gap:.5rem;width:100%;align-items:stretch}"+prefix+" .fx-accordion details{background:#164e63;min-width:0;flex:1;padding:.7rem;border:1px solid white}"+prefix+" .fx-accordion details:first-child{background:#14532d}"+prefix+" .fx-accordion details:last-child{background:#713f12}"+prefix+" .fx-accordion details[open]{flex:3}"
    elif key=="ascii-animation":
        markup='<pre class="fx-ascii">  .---.\n /  o  \\ \n|   ^   |\n \\ --- /\n  '+"'"+"---'"+'</pre><pre class="fx-ascii fx-ascii-alt">  .---.\n /  -  \\ \n|   ^   |\n \\ ___ /\n  '+"'"+"---'"+'</pre>'
        extra=prefix+" .fx-ascii{position:absolute;font:20px/1.1 monospace;color:var(--fx-stage-ink);white-space:pre}"+prefix+" .fx-ascii-alt{opacity:0}"+prefix+":has(input:checked) .fx-ascii:not(.fx-ascii-alt){opacity:0}"+prefix+":has(input:checked) .fx-ascii-alt{opacity:1}"
    elif key=="3d-parallax":
        markup='<div class="fx-depth"><span>Front</span><span>Middle</span><span>Back</span></div>'
        extra=prefix+" .fx-depth{width:150px;height:130px;position:relative;transform-style:preserve-3d;transform:perspective(500px) rotateX(10deg)}"+prefix+" .fx-depth span{position:absolute;inset:0;display:grid;place-items:center;background:var(--fx-color);border:2px solid white;color:var(--fx-ink);opacity:.8}"+prefix+" .fx-depth span:first-child{transform:translateZ(45px)}"+prefix+" .fx-depth span:last-child{transform:translateZ(-45px)}"+prefix+":has(input:checked) .fx-depth{transform:perspective(500px) rotateY(calc(-1 * var(--fx-angle))) rotateX(20deg)}"
    else:
        markup="".join('<span class="fx-pixel fx-q'+str(i)+'"></span>' for i in range(64))
        extra=prefix+" .fx-pixel{position:absolute;left:50%;top:50%;width:12px;height:12px;background:var(--fx-color)}"
        for i in range(64):
            x=(i%8-4)*12;y=(i//8-4)*12
            extra+=prefix+" .fx-q"+str(i)+"{opacity:"+str(1 if (i+i//8)%2 else .45)+";transform:translate("+str(x)+"px,"+str(y)+"px)}"+prefix+":has(input:checked) .fx-q"+str(i)+"{transform:translate(calc("+str(x)+"px * var(--fx-spread) + "+str((i%3-1)*5)+"px),calc("+str(y)+"px * 1.5));opacity:.35}"
    css+=extra
    if not c["reduced"]:
        css+="@media(prefers-reduced-motion:no-preference){"+prefix+" .fx-stage *{transition:transform var(--fx-time) ease,opacity var(--fx-time) ease,border-radius var(--fx-time) ease,clip-path var(--fx-time) ease,flex var(--fx-time) ease,box-shadow var(--fx-time) ease}}"
        if key=="ascii-animation":
            css+="@keyframes forge-ascii-blink{0%,49%{opacity:1}50%,100%{opacity:0}}@media(prefers-reduced-motion:no-preference){"+prefix+":has(input:checked) .fx-ascii{animation:forge-ascii-blink var(--fx-time) steps(1,end) infinite}"+prefix+":has(input:checked) .fx-ascii-alt{animation-direction:reverse}}"
    # Reduced mode still permits deliberate toggles, but no motion or transition.
    html='<section class="forge-effect-'+key+'"><h2>'+escape(title)+'</h2><p>'+escape(description)+'</p>'+toggle+'<div class="fx-stage">'+markup+'</div></section>'
    return html,css,c

def preview(config):
    markup,css,c=render(config)
    return {"html":'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><style>body{font:16px system-ui;margin:12px}button,input,summary{font:inherit}'+css+'</style><main>'+markup+'</main></html>',"markup":markup,"css":css,"config":c}
