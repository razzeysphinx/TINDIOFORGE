"""Account-owned local PNG assets and static image-powered website effects."""
import base64,binascii,hashlib,json,struct,zlib
from html import escape

MAX=450000
SIGNATURE=b"\x89PNG\r\n\x1a\n"
MODES={"image-reveal":1,"before-after":2,"image-accordion":2,"photo-pair":2}

def chunk(kind,data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",binascii.crc32(kind+data)&0xffffffff)

def clean_png(encoded):
    if not isinstance(encoded,str) or len(encoded)>MAX*4//3+8:
        raise ValueError("PNG upload too large")
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>MAX or not raw.startswith(SIGNATURE):
        raise ValueError("PNG required")
    at=8
    header=None
    compressed=[]
    ended=False
    idat_ended=False
    while at<len(raw):
        if at+12>len(raw):
            raise ValueError("Truncated PNG")
        size=struct.unpack_from(">I",raw,at)[0]
        kind=raw[at+4:at+8]
        end=at+12+size
        if end>len(raw) or not all(65<=x<=90 or 97<=x<=122 for x in kind):
            raise ValueError("Invalid PNG chunk")
        payload=raw[at+8:at+8+size]
        if binascii.crc32(kind+payload)&0xffffffff!=struct.unpack_from(">I",raw,at+8+size)[0]:
            raise ValueError("PNG checksum mismatch")
        if kind==b"IHDR":
            if header is not None or at!=8 or size!=13:
                raise ValueError("Invalid PNG header")
            header=payload
            w,h,depth,color,compression,filter_,interlace=struct.unpack(">IIBBBBB",header)
            if not 1<=w<=320 or not 1<=h<=320 or depth!=8 or color not in (2,6) or (compression,filter_,interlace)!=(0,0,0):
                raise ValueError("Only bounded non-interlaced RGB/RGBA PNG supported")
        elif kind==b"IDAT":
            if header is None or idat_ended:
                raise ValueError("Invalid image data ordering")
            compressed.append(payload)
        elif kind==b"IEND":
            if size or not compressed or end!=len(raw):
                raise ValueError("Invalid PNG ending")
            ended=True
            break
        else:
            if header is None or kind[0]&32==0 or kind in {b"acTL",b"fcTL",b"fdAT",b"tRNS"}:
                raise ValueError("Unsupported PNG chunk")
            if compressed:
                idat_ended=True
            # Drop all ancillary metadata, including text and profiles.
        at=end
    if not ended or header is None:
        raise ValueError("Incomplete PNG")
    stride=1+w*(4 if color==6 else 3)
    limit=h*stride
    decoder=zlib.decompressobj()
    try:
        decoded=decoder.decompress(b"".join(compressed),limit+1)
    except zlib.error as error:
        raise ValueError("Invalid PNG compression") from error
    if len(decoded)!=limit or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail or any(decoded[y*stride]>4 for y in range(h)):
        raise ValueError("Invalid bounded PNG image data")
    rebuilt=SIGNATURE+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(decoded,6))+chunk(b"IEND",b"")
    if len(rebuilt)>MAX:
        raise ValueError("Re-encoded PNG too large")
    return rebuilt,w,h

class Media:
    def __init__(self,service):
        self.service=service
        self.db=service.registry.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS media_asset(
          id INTEGER PRIMARY KEY,owner TEXT NOT NULL REFERENCES account(username),
          name TEXT NOT NULL,alt TEXT NOT NULL,digest TEXT NOT NULL,png BLOB NOT NULL,
          width INTEGER NOT NULL,height INTEGER NOT NULL,
          UNIQUE(owner,digest,alt,name))""")
    def upload(self,token,name,alt,png,authorized):
        owner,_=self.service.auth.identity(token)
        if authorized is not True or not isinstance(name,str) or not 1<=len(name.strip())<=100 or not isinstance(alt,str) or not 1<=len(alt.strip())<=200:
            raise ValueError("Media rights, name and alternative text required")
        raw,w,h=clean_png(png)
        digest=hashlib.sha256(raw).hexdigest()
        with self.db:
            row=self.db.execute("SELECT id FROM media_asset WHERE owner=? AND digest=? AND alt=? AND name=?",(owner,digest,alt.strip(),name.strip())).fetchone()
            if row:
                return {"id":row[0],"digest":digest}
            if self.db.execute("SELECT count(*) FROM media_asset WHERE owner=?",(owner,)).fetchone()[0]>=20:
                raise ValueError("Local media quota reached")
            i=self.db.execute("INSERT INTO media_asset(owner,name,alt,digest,png,width,height) VALUES (?,?,?,?,?,?,?)",(owner,name.strip(),alt.strip(),digest,raw,w,h)).lastrowid
        return {"id":i,"digest":digest}
    def list(self,token):
        owner,_=self.service.auth.identity(token)
        return [dict(id=i,name=n,alt=a,digest=d,width=w,height=h) for i,n,a,d,w,h in self.db.execute("SELECT id,name,alt,digest,width,height FROM media_asset WHERE owner=? ORDER BY id",(owner,))]
    def get(self,token,i):
        owner,_=self.service.auth.identity(token)
        row=self.db.execute("SELECT name,alt,digest,png,width,height FROM media_asset WHERE owner=? AND id=?",(owner,i)).fetchone()
        if not row:
            raise PermissionError("Media unavailable")
        n,a,d,p,w,h=row
        return dict(name=n,alt=a,digest=d,png=base64.b64encode(p).decode(),width=w,height=h)
    def remove(self,token,i):
        owner,_=self.service.auth.identity(token)
        if type(i) is not int or i<=0:
            raise ValueError("Invalid asset ID")
        self.get(token,i)
        # Never invalidate historical project revisions. Only unused assets can be removed.
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='project'").fetchone():
            rows=self.db.execute("SELECT brief FROM project WHERE owner=? UNION ALL SELECT h.brief FROM project_history h JOIN project p ON p.id=h.project_id WHERE p.owner=?",(owner,owner))
            for raw, in rows:
                brief=json.loads(raw)
                for key in ("media","canvas_motion"):
                    config=brief.get(key)
                    if isinstance(config,dict) and i in config.get("asset_ids",[]):
                        raise ValueError("Asset referenced by saved project or history")
        with self.db:
            self.db.execute("DELETE FROM media_asset WHERE owner=? AND id=?",(owner,i))
        return {"ok":True}
    def render(self,token,config):
        if not isinstance(config,dict) or set(config)!={"mode","title","asset_ids"} or not isinstance(config["mode"],str) or config["mode"] not in MODES:
            raise ValueError("Invalid media effect")
        title=config["title"]
        ids=config["asset_ids"]
        mode=config["mode"]
        if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(ids,list) or len(ids)!=MODES[mode] or any(type(i) is not int or i<=0 for i in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid media selection")
        assets=[self.get(token,i) for i in ids]
        def image(a):
            return '<img src="data:image/png;base64,'+a["png"]+'" alt="'+escape(a["alt"],quote=True)+'" width="'+str(a["width"])+'" height="'+str(a["height"])+'">'
        if mode=="before-after":
            body='<label><input type="checkbox" class="forge-media-toggle"> Show second image</label><div class="forge-media-compare">'+image(assets[0])+image(assets[1])+'</div>'
        elif mode=="image-accordion":
            body="".join('<details><summary>'+escape(a["name"])+'</summary>'+image(a)+'</details>' for a in assets)
        elif mode=="image-reveal":
            body='<label><input type="checkbox" class="forge-media-toggle"> Reveal image</label><div class="forge-media-reveal">'+image(assets[0])+'</div>'
        else:
            body='<div class="forge-media-pair">'+"".join('<figure>'+image(a)+'<figcaption>'+escape(a["name"])+'</figcaption></figure>' for a in assets)+'</div>'
        markup='<section class="forge-media forge-media-'+mode+'"><h2>'+escape(title)+'</h2>'+body+'</section>'
        return markup,CSS,{"mode":mode,"title":title,"assets":[{k:a[k] for k in ("name","alt","digest","width","height")} for a in assets],"rights":"User attested authorization; not independently verified"}

CSS=".forge-media img{display:block;width:100%;height:auto;max-width:320px;object-fit:contain}.forge-media-compare{display:grid;max-width:320px}.forge-media-compare img{grid-area:1/1;align-self:center;background:white}.forge-media-compare img+img{visibility:hidden}.forge-media-before-after:has(input:checked) .forge-media-compare img:first-child{visibility:hidden}.forge-media-before-after:has(input:checked) .forge-media-compare img+img{visibility:visible}.forge-media-reveal img{opacity:0;transform:translateY(12px)}.forge-media-image-reveal:has(input:checked) img{opacity:1;transform:none}@media(prefers-reduced-motion:no-preference){.forge-media-reveal img{transition:opacity .35s,transform .35s}}.forge-media-pair{display:flex;flex-wrap:wrap;gap:1rem}.forge-media-pair figure{flex:1 1 140px;min-width:0;margin:0}.forge-media details{max-width:320px}"
