"""Original design tokens, reusable account-owned presets and bounded CSS motion."""
import json
import re

FONTS={"system":"system-ui,sans-serif","editorial":"Georgia,serif","mono":"ui-monospace,monospace"}
DENSITY={"compact":"0.75rem","balanced":"1rem","spacious":"1.5rem"}
RADII={"square":"0","soft":"0.5rem","rounded":"1rem"}
MOTION={
    "none":"",
    "fade":"@keyframes forge-fade{from{opacity:0}to{opacity:1}}@media(prefers-reduced-motion:no-preference){main section{animation:forge-fade .35s ease-out}}",
    "rise":"@keyframes forge-rise{from{transform:translateY(8px);opacity:.5}to{transform:translateY(0);opacity:1}}@media(prefers-reduced-motion:no-preference){main section{animation:forge-rise .3s ease-out}}",
}
BODY={"small":"0.9375rem","standard":"1rem","large":"1.125rem"}
HEADING={"compact":"1.5rem","standard":"2rem","display":"clamp(2rem,5vw,3.5rem)"}
WIDTH={"narrow":"48rem","standard":"70rem","wide":"90rem"}
PALETTES={"paper":("#17212b","#ffffff","#115e59"),"warm":("#352b24","#faf5eb","#79401d"),"mist":("#1d352e","#eff7f2","#145443"),"cool":("#1e2c40","#eff4fa","#244d80")}
LINE_HEIGHT={"compact":"1.45","standard":"1.6","relaxed":"1.85"}
HEADING_FONTS={"inherit":"inherit",**FONTS}
DEFAULT={"palette":"paper","line_height":"standard","heading_font":"inherit","font":"system","density":"balanced","radius":"square","motion":"none","body_size":"standard","heading_size":"standard","content_width":"standard"}

def normalize(design=None):
    if design is None:
        return dict(DEFAULT)
    if not isinstance(design,dict) or set(design)-set(DEFAULT):
        raise ValueError("Unknown design token")
    result={**DEFAULT,**design}
    for key,values in (("font",FONTS),("density",DENSITY),("radius",RADII),("motion",MOTION),("body_size",BODY),("heading_size",HEADING),("content_width",WIDTH),("palette",PALETTES),("line_height",LINE_HEIGHT),("heading_font",HEADING_FONTS)):
        if not isinstance(result[key],str) or result[key] not in values:
            raise ValueError("Invalid design token")
    return result

def tokens(accent,design=None):
    if not isinstance(accent,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",accent):
        raise ValueError("Invalid accent")
    design=normalize(design)
    foreground,background,link=PALETTES[design["palette"]]
    return dict(accent=accent.lower(),foreground=foreground,background=background,link=link,line_height=LINE_HEIGHT[design["line_height"]],heading_font=HEADING_FONTS[design["heading_font"]],font=FONTS[design["font"]],spacing=DENSITY[design["density"]],radius=RADII[design["radius"]],motion=design["motion"],body_size=BODY[design["body_size"]],heading_size=HEADING[design["heading_size"]],content_width=WIDTH[design["content_width"]])

def css_tokens(accent,design=None):
    values=tokens(accent,design)
    return ":root{"+ "".join("--forge-"+key+":"+value+";" for key,value in values.items() if key!="motion")+"}"+MOTION[values["motion"]]

class Designs:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS design_system(
          id INTEGER PRIMARY KEY,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,accent TEXT NOT NULL,design TEXT NOT NULL,UNIQUE(owner,name))""")
    def save(self,token,name,accent,design=None):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:
            raise ValueError("Design name required")
        design=normalize(design)
        tokens(accent,design)
        with self.db:
            self.db.execute("INSERT INTO design_system(owner,name,accent,design) VALUES (?,?,?,?) ON CONFLICT(owner,name) DO UPDATE SET accent=excluded.accent,design=excluded.design",(owner,name.strip(),accent,json.dumps(design)))
        return {"ok":True}
    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,accent=a,design=json.loads(d)) for i,n,a,d in self.db.execute("SELECT id,name,accent,design FROM design_system WHERE owner=? ORDER BY name",(owner,))]
