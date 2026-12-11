import base64,struct,zlib,unittest,json
from forge_media import Media,chunk,SIGNATURE,clean_png
from forge_registry import Registry
from forge_service import ForgeService
from forge_assembly import assemble
from forge_projects import Projects

def image_fixture():
    raw=SIGNATURE+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"tEXt",b"private\x00metadata")+chunk(b"IDAT",zlib.compress(b"\x00\xff\x00\x00"))+chunk(b"IEND",b"")
    return base64.b64encode(raw).decode()
class MediaTests(unittest.TestCase):
    def test_bounded_and_owned_media(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-1")
        a=s.auth.login("a","long-password-1")
        b=s.auth.login("b","long-password-1")
        m=Media(s)
        png=image_fixture()
        clean,w,h=clean_png(png)
        self.assertNotIn(b"private",clean)
        self.assertEqual((w,h),(1,1))
        with self.assertRaises(ValueError):
            m.upload(a,"Image","Alt",png,False)
        i=m.upload(a,"Image","Red test pixel",png,True)["id"]
        self.assertEqual(m.upload(a,"Image","Red test pixel",png,True)["id"],i)
        self.assertEqual(m.list(b),[])
        with self.assertRaises(PermissionError):
            m.get(b,i)
        brief=dict(name="Cafe",industry="restaurant",description="",items=["Coffee"],media={"mode":"image-reveal","title":"Our photo","asset_ids":[i]})
        p=Projects(s)
        p.save(a,brief)
        result=assemble(s,a,brief)
        self.assertIn('alt="Red test pixel"',result["index.html"])
        self.assertIn("data:image/png;base64,",result["index.html"])
        self.assertEqual(json.loads(result["QUALITY.json"])["passed"],json.loads(result["QUALITY.json"])["total"])
        self.assertIn("MEDIA.json",result)
        with self.assertRaises(PermissionError):
            assemble(s,b,brief)
        with self.assertRaises(ValueError):
            clean_png(base64.b64encode(b"not an image").decode())

    def test_invalid_compression_and_removal(self):
        invalid=SIGNATURE+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",b"broken")+chunk(b"IEND",b"")
        with self.assertRaises(ValueError):
            clean_png(base64.b64encode(invalid).decode())
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("a","long-password-1")
        token=s.auth.login("a","long-password-1")
        m=Media(s)
        i=m.upload(token,"Image","Red pixel",image_fixture(),True)["id"]
        j=m.upload(token,"Second","Second red pixel",image_fixture(),True)["id"]
        for mode in ("before-after","image-accordion","photo-pair"):
            html,css,metadata=m.render(token,{"mode":mode,"title":"Test","asset_ids":[i,j]})
            self.assertEqual(html.count("data:image/png;base64,"),2)
            self.assertEqual(len(metadata["assets"]),2)
        p=Projects(s)
        brief=dict(name="Cafe",industry="restaurant",description="",items=["Coffee"],media={"mode":"image-reveal","title":"Photo","asset_ids":[i]})
        saved=p.save(token,brief)
        brief["media"]=None
        p.save(token,brief,saved["id"],saved["revision"])
        with self.assertRaises(ValueError):
            m.remove(token,i)
        self.assertEqual(m.remove(token,j),{"ok":True})
        self.assertEqual(len(m.list(token)),1)
