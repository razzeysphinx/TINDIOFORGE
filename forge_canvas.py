"""Validated responsive block layout. No arbitrary CSS or HTML in briefs."""
from html import escape
SPANS={"full":12,"half":6,"third":4,"quarter":3}
OPTIONS={"tablet":set(SPANS)|{"auto"},"mobile":{"full","half","auto"},"padding":{"none","small","medium","large"},"align":{"start","center","end"},"surface":{"plain","panel","accent-line","outlined"},"group":{"none","start","continue"},"subgroup":{"none","start","continue"},"group_span":set(SPANS),"subgroup_span":set(SPANS)}
MAX_EXTRA_DEPTH=6
COLUMNS={"auto"}|{str(n) for n in range(1,13)}
OPTIONS.update({key:COLUMNS for key in ("column","tablet_column","mobile_column")})
GAPS={"none":"0","small":".5rem","medium":"1rem","large":"2rem","extra":"4rem"}
OPTIONS.update({key:set(GAPS) for key in ("offset","tablet_offset","mobile_offset")})
PADDING={"none":"0","small":".5rem","medium":"1rem","large":"2rem"}
HEIGHTS={"auto":"0","small":"8rem","medium":"14rem","large":"20rem"}
OPTIONS.update({"tablet_padding":set(PADDING)|{"auto"},"mobile_padding":set(PADDING)|{"auto"},"min_height":set(HEIGHTS),"tablet_height":set(HEIGHTS)|{"inherit"},"mobile_height":set(HEIGHTS)|{"inherit"},"self_align":{"start","center","end","stretch"}})
CSS="main.forge-canvas{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--forge-spacing,1rem);align-items:start}.forge-canvas-item,.forge-canvas-group{min-width:0;overflow-wrap:anywhere;box-sizing:border-box}.forge-canvas-group{grid-column:span 12;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:var(--forge-spacing,1rem);align-items:start}.forge-canvas-item>section{margin:0}.forge-pad-small{padding:.5rem}.forge-pad-medium{padding:1rem}.forge-pad-large{padding:2rem}.forge-align-center{text-align:center}.forge-align-end{text-align:end}.forge-surface-panel{border:1px solid #bbb;border-radius:var(--forge-radius,8px)}"
for name,span in SPANS.items():
    CSS+=f".forge-canvas-item.forge-span-{name},.forge-canvas-group.forge-group-span-{name}{{grid-column:span {span}}}"
CSS+="@media(max-width:900px){.forge-canvas-item.forge-span-third,.forge-canvas-item.forge-span-quarter{grid-column:span 6}"
for name,span in SPANS.items():
    CSS+=f".forge-canvas-item.forge-tablet-{name}{{grid-column:span {span}}}"
CSS+="}@media(max-width:900px){.forge-canvas-group.forge-group-span-third,.forge-canvas-group.forge-group-span-quarter{grid-column:span 6}}@media(max-width:640px){.forge-canvas-group[class*=forge-group-span-]{grid-column:span 12}.forge-canvas-item.forge-span-full,.forge-canvas-item.forge-span-half,.forge-canvas-item.forge-span-third,.forge-canvas-item.forge-span-quarter{grid-column:span 12}.forge-canvas-item.forge-mobile-full{grid-column:span 12}.forge-canvas-item.forge-mobile-half{grid-column:span 6}}"

# Explicit column positions apply only within their own breakpoint; default sparse
# auto-placement remains unchanged for existing projects.
for name,span in SPANS.items():
    CSS+=f".forge-canvas-item.forge-span-{name}{{--forge-columns:{span}}}"
CSS+="@media(min-width:641px) and (max-width:900px){.forge-canvas-item.forge-span-third,.forge-canvas-item.forge-span-quarter{--forge-columns:6}"
for name,span in SPANS.items():
    CSS+=f".forge-canvas-item.forge-tablet-{name}{{--forge-columns:{span}}}"
CSS+="}@media(max-width:640px){.forge-canvas-item[class*=forge-span-]{--forge-columns:12}.forge-canvas-item.forge-mobile-half{--forge-columns:6}}"
for query,prefix in (("(min-width:901px)","column"),("(min-width:641px) and (max-width:900px)","tablet-column"),("(max-width:640px)","mobile-column")):
    CSS+="@media"+query+"{"
    for n in range(1,13):
        CSS+=f".forge-canvas-item.forge-{prefix}-{n}{{grid-column:{n}/span var(--forge-columns)}}"
    CSS+="}"

# Offset is a bounded leading space in normal flow, not absolute positioning.
for query,prefix in (("(min-width:901px)","offset"),("(min-width:641px) and (max-width:900px)","tablet-offset"),("(max-width:640px)","mobile-offset")):
    CSS+="@media"+query+"{"
    for name,value in GAPS.items():
        CSS+=f".forge-canvas-item.forge-{prefix}-{name}{{margin-block-start:{value}}}"
    CSS+="}"

# Explicit responsive padding and minimum heights never clip content or alter DOM order.
for name,value in HEIGHTS.items():
    CSS+=f".forge-canvas-item.forge-height-{name}{{min-height:{value}}}"
for query,prefix in (("(min-width:641px) and (max-width:900px)","tablet"),("(max-width:640px)","mobile")):
    CSS+="@media"+query+"{"
    for name,value in PADDING.items():
        CSS+=f".forge-canvas-item.forge-{prefix}-pad-{name}{{padding:{value}}}"
    for name,value in HEIGHTS.items():
        CSS+=f".forge-canvas-item.forge-{prefix}-height-{name}{{min-height:{value}}}"
    CSS+="}"
for name in ("start","center","end","stretch"):
    CSS+=f".forge-canvas-item.forge-self-{name}{{align-self:{name}}}"
CSS+=".forge-canvas-item.forge-surface-accent-line{border-inline-start:3px solid var(--forge-accent,#555)}.forge-canvas-item.forge-surface-outlined{border:1px solid var(--forge-foreground,#17212b);border-radius:var(--forge-radius,8px)}"

def effective_span(entry,key):
    span=entry["span"]
    if key=="tablet_column":
        return SPANS[entry["tablet"]] if entry.get("tablet","auto")!="auto" else (6 if span in {"third","quarter"} else SPANS[span])
    if key=="mobile_column":
        return 6 if entry.get("mobile")=="half" else 12
    return SPANS[span]

def arrange(blocks,plan):
    if plan is None:
        return "".join(blocks.values()),"",None
    if not isinstance(plan,list) or len(plan)!=len(blocks):
        raise ValueError("Layout must include every enabled block exactly once")
    seen=set()
    validated=[]
    grouped=False
    subgrouped=False
    group_span="full"
    subgroup_span="full"
    nested=[]
    for entry in plan:
        if not isinstance(entry,dict) or not {"key","span"}<=set(entry) or set(entry)-({"key","span","nested"}|set(OPTIONS)):
            raise ValueError("Invalid layout block")
        key,span=entry["key"],entry["span"]
        if not isinstance(key,str) or key not in blocks or key in seen or not isinstance(span,str) or span not in SPANS:
            raise ValueError("Unknown or duplicate layout block")
        for option,values in OPTIONS.items():
            if option in entry and (not isinstance(entry[option],str) or entry[option] not in values):
                raise ValueError("Invalid layout property")
        for column in ("column","tablet_column","mobile_column"):
            start=entry.get(column,"auto")
            if start!="auto" and int(start)+effective_span(entry,column)-1>12:
                raise ValueError("Column position exceeds responsive grid")
        if key=="section:request" and (span!="full" or any(entry.get(k,"auto") not in {"full","auto"} for k in ("tablet","mobile"))):
            raise ValueError("Request form must remain full width")
        group=entry.get("group","none")
        if group=="continue" and not grouped:
            raise ValueError("Group continuation requires a preceding group start")
        if group!="continue":
            subgrouped=False
            group_span=entry.get("group_span","full") if group=="start" else "full"
        if "group_span" in entry and group!="start":
            raise ValueError("Group width belongs to group start")
        grouped=group in {"start","continue"}
        sub=entry.get("subgroup","none")
        if sub!="none" and not grouped:
            raise ValueError("Subgroup requires an outer group")
        if sub=="continue" and not subgrouped:
            raise ValueError("Subgroup continuation requires a preceding subgroup start")
        if "subgroup_span" in entry and sub!="start":
            raise ValueError("Subgroup width belongs to subgroup start")
        if sub!="continue":
            subgroup_span=entry.get("subgroup_span","full") if sub=="start" else "full"
        subgrouped=sub in {"start","continue"}
        levels=entry.get("nested",[])
        if not isinstance(levels,list) or len(levels)>MAX_EXTRA_DEPTH:
            raise ValueError("Invalid nested group depth")
        if levels and not subgrouped:
            raise ValueError("Nested groups require an inner group")
        previous=nested if group=="continue" and sub=="continue" else []
        nested=[]
        for depth,mode in enumerate(levels):
            if mode=="continue" and depth<len(previous) and all(x=="continue" for x in levels[:depth]):
                nested.append(previous[depth])
            elif isinstance(mode,str) and mode.startswith("start:") and mode[6:] in SPANS:
                nested.append(mode[6:])
            else:
                raise ValueError("Invalid nested group or continuation")
        if key=="section:request" and (group_span!="full" or subgroup_span!="full" or any(width!="full" for width in nested)):
            raise ValueError("Request form requires full-width parent groups")
        seen.add(key)
        validated.append(dict(entry))
    result=[]
    grouped=False
    subgrouped=False
    depth=0
    for e in validated:
        group=e.get("group","none")
        sub=e.get("subgroup","none")
        levels=e.get("nested",[])
        common=0
        if group=="continue" and sub=="continue":
            for mode in levels:
                if mode!="continue":
                    break
                common+=1
        result.extend("</div>" for _ in range(depth-common))
        depth=common
        if subgrouped and (group!="continue" or sub!="continue"):
            result.append("</div>")
            subgrouped=False
        if grouped and group!="continue":
            result.append("</div>")
            grouped=False
        if group=="start":
            width=e.get("group_span","full")
            result.append('<div class="forge-canvas-group'+(' forge-group-span-'+width if width!="full" else '')+'">')
            grouped=True
        if sub=="start":
            width=e.get("subgroup_span","full")
            result.append('<div class="forge-canvas-group forge-canvas-subgroup'+(' forge-group-span-'+width if width!="full" else '')+'">')
            subgrouped=True
        for mode in levels[common:]:
            width=mode[6:]
            result.append('<div class="forge-canvas-group forge-canvas-deep-group forge-group-span-'+width+'">')
            depth+=1
        if blocks[e["key"]]:
            classes=["forge-canvas-item","forge-span-"+e["span"]]
            for key,prefix in (("tablet","tablet"),("mobile","mobile"),("padding","pad"),("align","align"),("surface","surface"),("column","column"),("tablet_column","tablet-column"),("mobile_column","mobile-column"),("offset","offset"),("tablet_offset","tablet-offset"),("mobile_offset","mobile-offset"),("tablet_padding","tablet-pad"),("mobile_padding","mobile-pad"),("min_height","height"),("tablet_height","tablet-height"),("mobile_height","mobile-height"),("self_align","self")):
                if key in e:
                    classes.append("forge-"+prefix+"-"+e[key])
            result.append('<div class="'+" ".join(classes)+'" data-forge-block="'+escape(e["key"],quote=True)+'">'+blocks[e["key"]]+'</div>')
    result.extend("</div>" for _ in range(depth))
    if subgrouped:
        result.append("</div>")
    if grouped:
        result.append("</div>")
    return "".join(result),CSS,validated


STYLE_KEYS=frozenset(("padding","tablet_padding","mobile_padding","min_height","tablet_height","mobile_height","self_align","align","surface","offset","tablet_offset","mobile_offset"))
def normalize_style(style):
    if not isinstance(style,dict) or set(style)-STYLE_KEYS:
        raise ValueError("Invalid block style")
    if any(not isinstance(v,str) or v not in OPTIONS[k] for k,v in style.items()):
        raise ValueError("Invalid block style value")
    return dict(style)

class BlockStyles:
    """Account-owned cosmetic snapshots, never live project references."""
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS block_style(
            id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL REFERENCES account(username),
            name TEXT NOT NULL,style TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,
            UNIQUE(owner,name))""")
    def list(self,token):
        import json
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,style=json.loads(s),revision=r) for i,n,s,r in self.db.execute("SELECT id,name,style,revision FROM block_style WHERE owner=? ORDER BY name,id",(owner,))]
    def save(self,token,name,style,preset_id=None,revision=None):
        import json
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:
            raise ValueError("Style name required")
        payload=json.dumps(normalize_style(style),sort_keys=True)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if preset_id is None:
                if revision is not None:
                    raise ValueError("Unexpected revision")
                if self.db.execute("SELECT count(*) FROM block_style WHERE owner=?",(owner,)).fetchone()[0]>=100:
                    raise ValueError("Maximum 100 saved styles")
                i=self.db.execute("INSERT INTO block_style(owner,name,style) VALUES (?,?,?)",(owner,name.strip(),payload)).lastrowid
                return {"id":i,"revision":1}
            if type(preset_id) is not int or type(revision) is not int or revision<1:
                raise ValueError("Invalid style revision")
            if self.db.execute("UPDATE block_style SET name=?,style=?,revision=revision+1 WHERE owner=? AND id=? AND revision=?",(name.strip(),payload,owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Style unavailable or revision conflict")
            return {"id":preset_id,"revision":revision+1}
    def remove(self,token,preset_id,revision):
        owner,_=self.service.auth.identity(token)
        if type(preset_id) is not int or type(revision) is not int or revision<1:
            raise ValueError("Invalid style identity")
        with self.db:
            if self.db.execute("DELETE FROM block_style WHERE owner=? AND id=? AND revision=?",(owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Style unavailable or revision conflict")
        return {"ok":True}
