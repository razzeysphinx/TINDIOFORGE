"""Validated responsive block layout. No arbitrary CSS or HTML in briefs."""
from html import escape
SPANS={"full":12,"half":6,"third":4,"quarter":3}
OPTIONS={"tablet":set(SPANS)|{"auto"},"mobile":{"full","half","auto"},"padding":{"none","small","medium","large"},"align":{"start","center","end"},"surface":{"plain","panel"},"group":{"none","start","continue"}}
CSS="main.forge-canvas{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--forge-spacing,1rem);align-items:start}.forge-canvas-item,.forge-canvas-group{min-width:0;overflow-wrap:anywhere;box-sizing:border-box}.forge-canvas-group{grid-column:span 12;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--forge-spacing,1rem);align-items:start}.forge-canvas-item>section{margin:0}.forge-pad-small{padding:.5rem}.forge-pad-medium{padding:1rem}.forge-pad-large{padding:2rem}.forge-align-center{text-align:center}.forge-align-end{text-align:end}.forge-surface-panel{border:1px solid #bbb;border-radius:var(--forge-radius,8px)}"
for name,span in SPANS.items():
    CSS+=f".forge-canvas-item.forge-span-{name}{{grid-column:span {span}}}"
CSS+="@media(max-width:900px){.forge-canvas-item.forge-span-third,.forge-canvas-item.forge-span-quarter{grid-column:span 6}"
for name,span in SPANS.items():
    CSS+=f".forge-canvas-item.forge-tablet-{name}{{grid-column:span {span}}}"
CSS+="}@media(max-width:640px){.forge-canvas-item.forge-span-full,.forge-canvas-item.forge-span-half,.forge-canvas-item.forge-span-third,.forge-canvas-item.forge-span-quarter{grid-column:span 12}.forge-canvas-item.forge-mobile-full{grid-column:span 12}.forge-canvas-item.forge-mobile-half{grid-column:span 6}}"

def arrange(blocks,plan):
    if plan is None:
        return "".join(blocks.values()),"",None
    if not isinstance(plan,list) or len(plan)!=len(blocks):
        raise ValueError("Layout must include every enabled block exactly once")
    seen=set()
    validated=[]
    grouped=False
    for entry in plan:
        if not isinstance(entry,dict) or not {"key","span"}<=set(entry) or set(entry)-({"key","span"}|set(OPTIONS)):
            raise ValueError("Invalid layout block")
        key,span=entry["key"],entry["span"]
        if not isinstance(key,str) or key not in blocks or key in seen or not isinstance(span,str) or span not in SPANS:
            raise ValueError("Unknown or duplicate layout block")
        for option,values in OPTIONS.items():
            if option in entry and (not isinstance(entry[option],str) or entry[option] not in values):
                raise ValueError("Invalid layout property")
        if key=="section:request" and (span!="full" or any(entry.get(k,"auto") not in {"full","auto"} for k in ("tablet","mobile"))):
            raise ValueError("Request form must remain full width")
        group=entry.get("group","none")
        if group=="continue" and not grouped:
            raise ValueError("Group continuation requires a preceding group start")
        grouped=group in {"start","continue"}
        seen.add(key)
        validated.append(dict(entry))
    result=[]
    grouped=False
    for e in validated:
        group=e.get("group","none")
        if grouped and group!="continue":
            result.append("</div>")
            grouped=False
        if group=="start":
            result.append('<div class="forge-canvas-group">')
            grouped=True
        if blocks[e["key"]]:
            classes=["forge-canvas-item","forge-span-"+e["span"]]
            for key,prefix in (("tablet","tablet"),("mobile","mobile"),("padding","pad"),("align","align"),("surface","surface")):
                if key in e:
                    classes.append("forge-"+prefix+"-"+e[key])
            result.append('<div class="'+" ".join(classes)+'" data-forge-block="'+escape(e["key"],quote=True)+'">'+blocks[e["key"]]+'</div>')
    if grouped:
        result.append("</div>")
    return "".join(result),CSS,validated
