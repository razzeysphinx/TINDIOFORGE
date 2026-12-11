"""Validated ordered block layout, responsive by design; never accepts arbitrary HTML from briefs."""
from html import escape
SPANS={"full":12,"half":6,"third":4}
CSS="main.forge-canvas{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--forge-spacing,1rem);align-items:start}main.forge-canvas>.forge-canvas-item{min-width:0;overflow-wrap:anywhere}main.forge-canvas>.forge-span-full{grid-column:span 12}main.forge-canvas>.forge-span-half{grid-column:span 6}main.forge-canvas>.forge-span-third{grid-column:span 4}@media(max-width:900px){main.forge-canvas>.forge-span-third{grid-column:span 6}}@media(max-width:640px){main.forge-canvas>.forge-canvas-item{grid-column:span 12}}"
def arrange(blocks,plan):
    if plan is None:
        return "".join(blocks.values()),"",None
    if not isinstance(plan,list) or len(plan)!=len(blocks):
        raise ValueError("Layout must include every enabled block exactly once")
    seen=set()
    validated=[]
    for entry in plan:
        if not isinstance(entry,dict) or set(entry)!={"key","span"}:
            raise ValueError("Invalid layout block")
        key,span=entry["key"],entry["span"]
        if not isinstance(key,str) or key not in blocks or key in seen or not isinstance(span,str) or span not in SPANS:
            raise ValueError("Unknown or duplicate layout block")
        if key=="section:request" and span!="full":
            raise ValueError("Request form must remain full width")
        seen.add(key)
        validated.append({"key":key,"span":span})
    body="".join('<div class="forge-canvas-item forge-span-'+e["span"]+'" data-forge-block="'+escape(e["key"],quote=True)+'">'+blocks[e["key"]]+'</div>' for e in validated if blocks[e["key"]])
    return body,CSS,validated
