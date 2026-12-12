"""Local account-owned estimate configurations, separate from public runtime."""
import json
from forge_application import normalize

class ApplicationPresets:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS application_preset(
          id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,configuration TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,
          UNIQUE(owner,name))""")

    @staticmethod
    def valid_id(value):
        return type(value) is int and 1<=value<=2**53-1

    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,revision=r,currency=c) for i,n,r,c in self.db.execute("SELECT id,name,revision,json_extract(configuration,'$.currency') FROM application_preset WHERE owner=? ORDER BY name,id",(owner,))]

    def read(self,token,preset_id,items):
        owner,_=self.service.auth.identity(token)
        if not self.valid_id(preset_id):
            raise ValueError("Invalid application preset ID")
        row=self.db.execute("SELECT name,configuration,revision FROM application_preset WHERE owner=? AND id=?",(owner,preset_id)).fetchone()
        if not row:
            raise LookupError("Application preset unavailable")
        configuration=json.loads(row[1])
        # Do not add missing catalog items or remap rates automatically.
        validated=normalize(configuration,items)
        return dict(id=preset_id,name=row[0],application=validated,revision=row[2])

    def save(self,token,name,application,items,preset_id=None,revision=None):
        owner,_=self.service.auth.identity(token)
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:
            raise ValueError("Preset name required")
        checked=normalize(application,items)
        if checked is None:
            raise ValueError("Enable estimate application first")
        payload=json.dumps(checked,ensure_ascii=False)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if preset_id is None:
                if revision is not None:
                    raise ValueError("Unexpected revision")
                if self.db.execute("SELECT count(*) FROM application_preset WHERE owner=?",(owner,)).fetchone()[0]>=50:
                    raise ValueError("Maximum 50 saved application presets")
                i=self.db.execute("INSERT INTO application_preset(owner,name,configuration) VALUES (?,?,?)",(owner,name.strip(),payload)).lastrowid
                return dict(id=i,revision=1)
            if not self.valid_id(preset_id) or not self.valid_id(revision):
                raise ValueError("Invalid preset revision")
            result=self.db.execute("UPDATE application_preset SET name=?,configuration=?,revision=revision+1 WHERE owner=? AND id=? AND revision=?",(name.strip(),payload,owner,preset_id,revision))
            if result.rowcount!=1:
                raise ValueError("Preset unavailable or revision conflict")
            return dict(id=preset_id,revision=revision+1)

    def remove(self,token,preset_id,revision):
        owner,_=self.service.auth.identity(token)
        if not self.valid_id(preset_id) or not self.valid_id(revision):
            raise ValueError("Invalid preset revision")
        with self.db:
            if self.db.execute("DELETE FROM application_preset WHERE owner=? AND id=? AND revision=?",(owner,preset_id,revision)).rowcount!=1:
                raise ValueError("Preset unavailable or revision conflict")
        return {"ok":True}
