"""Private reusable business configuration, never live orders or inventory."""
import json
from forge_business import normalize as normalize_business
from forge_commerce import normalize as normalize_cart
from forge_industries import PROFILES

def validate(industry,items,settings,commerce):
    if industry not in PROFILES or not isinstance(items,list) or len(items)>100 or any(not isinstance(item,str) or not 1<=len(item.strip())<=200 for item in items):
        raise ValueError("Invalid catalog")
    settings=normalize_business(industry,items,settings)
    commerce=normalize_cart(industry,items,commerce,settings)
    return {"industry":industry,"business_settings":settings,"commerce":commerce}

class BusinessPresets:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS business_preset(
          id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,configuration TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,
          UNIQUE(owner,name))""")
    @staticmethod
    def valid_id(value):
        return type(value) is int and 1<=value<=2**53-1
    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,revision=r,industry=k) for i,n,r,k in self.db.execute("SELECT id,name,revision,json_extract(configuration,'$.industry') FROM business_preset WHERE owner=? ORDER BY name,id",(owner,))]
    def read(self,token,preset_id,industry,items):
        owner,_=self.service.auth.identity(token)
        if not self.valid_id(preset_id):
            raise ValueError("Invalid preset ID")
        row=self.db.execute("SELECT name,configuration,revision FROM business_preset WHERE owner=? AND id=?",(owner,preset_id)).fetchone()
        if not row:
            raise LookupError("Preset unavailable")
        config=json.loads(row[1])
        if industry!=config["industry"]:
            raise ValueError("Match the saved industry")
        return dict(id=preset_id,name=row[0],revision=row[2],**validate(industry,items,config["business_settings"],config["commerce"]))
    def save(self,token,name,industry,items,business_settings,commerce,preset_id=None,revision=None):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:
            raise ValueError("Preset name required")
        payload=json.dumps(validate(industry,items,business_settings,commerce),ensure_ascii=False)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if preset_id is None:
                if revision is not None:
                    raise ValueError("Unexpected revision")
                if self.db.execute("SELECT count(*) FROM business_preset WHERE owner=?",(owner,)).fetchone()[0]>=50:
                    raise ValueError("Maximum 50 business presets")
                i=self.db.execute("INSERT INTO business_preset(owner,name,configuration) VALUES (?,?,?)",(owner,name.strip(),payload)).lastrowid
                return dict(id=i,revision=1)
            if not self.valid_id(preset_id) or not self.valid_id(revision):
                raise ValueError("Invalid preset revision")
            result=self.db.execute("UPDATE business_preset SET name=?,configuration=?,revision=revision+1 WHERE owner=? AND id=? AND revision=?",(name.strip(),payload,owner,preset_id,revision))
            if result.rowcount!=1:
                raise ValueError("Preset unavailable or revision conflict")
            return dict(id=preset_id,revision=revision+1)
    def remove(self,token,preset_id,revision):
        owner,_=self.service.auth.identity(token)
        if not self.valid_id(preset_id) or not self.valid_id(revision):
            raise ValueError("Invalid preset revision")
        with self.db:
            if self.db.execute("DELETE FROM business_preset WHERE owner=? AND id=? AND revision=?",(owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Preset unavailable or revision conflict")
        return {"ok":True}
