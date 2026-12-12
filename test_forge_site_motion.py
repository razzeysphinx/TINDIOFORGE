
import unittest,json,struct,base64
from forge_registry import Registry
from forge_service import ForgeService
from forge_media import Media
from forge_assembly import assemble
from forge_quality import audit
from forge_site_motion import MODES,SCRIPT
OBJ_FIXTURE='v 0 0 0\nv 2 0 0\nv 0 1 0\nv 0 0 1\nf 1 2 3\nf 1 2 4\nf 1 3 4\nf 2 3 4'
def gltf_fixture(kind="glb"):
    payload=struct.pack("<12f12H",0,0,0,2,0,0,0,1,0,0,0,1,0,1,2,0,1,3,0,2,3,1,2,3)
    doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":len(payload)}],"bufferViews":[{"buffer":0,"byteLength":48,"target":34962},{"buffer":0,"byteOffset":48,"byteLength":24,"target":34963}],"accessors":[{"bufferView":0,"componentType":5126,"count":4,"type":"VEC3"},{"bufferView":1,"componentType":5123,"count":12,"type":"SCALAR"}],"meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1}]}],"nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0}
    if kind=="gltf":
        doc["buffers"][0]["uri"]="data:application/octet-stream;base64,"+base64.b64encode(payload).decode()
        return json.dumps(doc).encode()
    chunk=json.dumps(doc,separators=(",",":")).encode()
    chunk+=b" "*(-len(chunk)%4)
    return struct.pack("<4sIIII",b"glTF",2,28+len(chunk)+len(payload),len(chunk),0x4e4f534a)+chunk+struct.pack("<II",len(payload),0x004e4942)+payload
from test_forge_media import image_fixture
class SiteMotionTests(unittest.TestCase):
    def test_modes_and_script_allowlist(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("owner","long-password-1")
        s.auth.create_account("other","long-password-1")
        t=s.auth.login("owner","long-password-1")
        other=s.auth.login("other","long-password-1")
        m=Media(s)
        ids=[m.upload(t,n,n,image_fixture(),True)["id"] for n in ("One","Two")]
        for mode in MODES:
            brief=dict(name="Demo",industry="retail",description="",items=["Item"],canvas_motion=dict(mode=mode,title="Motion",asset_ids=ids,intensity=60,progress=50,duration=1200))
            if mode=="obj-mesh-viewer":
                brief["canvas_motion"].update(asset_ids=[],obj=OBJ_FIXTURE,description="Fixture tetrahedron",authorized=True)
            if mode=="gltf-mesh-viewer":
                brief["canvas_motion"].update(asset_ids=[],format="glb",model=base64.b64encode(gltf_fixture()).decode(),description="Fixture tetrahedron",authorized=True)
            result=assemble(s,t,brief)
            self.assertIn(SCRIPT,result)
            self.assertEqual(json.loads(result["CANVAS_MOTION.json"])["mode"],mode)
            if mode in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"}:
                self.assertIn("WebGL shader",json.loads(result["CANVAS_MOTION.json"])["runtime"])
                self.assertIn("gl.drawArrays",result[SCRIPT])
            self.assertEqual(audit(result)["passed"],audit(result)["total"])
            if mode not in {"obj-mesh-viewer","gltf-mesh-viewer"}:
                with self.assertRaises(PermissionError):
                    assemble(s,other,brief)
        result[SCRIPT]+="alert(1)"
        self.assertLess(audit(result)["passed"],audit(result)["total"])

    def test_carousel_requires_multiple_images(self):
        from forge_site_motion import normalize
        config=dict(mode="product-carousel-3d",title="Viewer",asset_ids=[1],intensity=60,progress=50,duration=1200)
        with self.assertRaises(ValueError):
            normalize(config)
        self.assertEqual(normalize(dict(config,asset_ids=[1,2]))["mode"],"product-carousel-3d")

    def test_restricted_obj_validation(self):
        from forge_site_motion import parse_obj,normalize
        mesh=parse_obj(OBJ_FIXTURE)
        self.assertEqual(len(mesh["vertices"]),4)
        self.assertEqual(len(mesh["faces"]),4)
        for extra in ("mtllib https://example.invalid/x","usemtl foo","f 1/2 2/3 3/4","f -1 2 3","f 1 2 99","f 1 1 2","v NaN 0 0","v 1e99 0 0","v 100001 0 0","<script>alert(1)</script>","f 1 2 3 4","v 0 0 0"):
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                parse_obj(OBJ_FIXTURE+"\n"+extra)
        config=dict(mode="obj-mesh-viewer",title="Mesh",asset_ids=[],intensity=60,progress=50,duration=1200,obj=OBJ_FIXTURE,description="Actual mesh",authorized=True)
        normalize(config)
        for change in ({"authorized":False},{"description":""},{"asset_ids":[1]},{"obj":"x"*5001}):
            with self.assertRaises(ValueError):
                normalize(dict(config,**change))

    def test_restricted_gltf_and_glb(self):
        from forge_site_motion import parse_gltf,parse_obj,normalize
        for kind in ("glb","gltf"):
            source=gltf_fixture(kind)
            self.assertEqual(parse_gltf(source,kind),parse_obj(OBJ_FIXTURE))
            config=dict(mode="gltf-mesh-viewer",format=kind,model=base64.b64encode(source).decode(),title="Mesh",asset_ids=[],intensity=60,progress=50,duration=1200,description="Actual mesh",authorized=True)
            self.assertEqual(normalize(config),config)
        raw=gltf_fixture("gltf")
        for mutate in (
            lambda d:d.update(extensionsRequired=["unknown"]),
            lambda d:d["buffers"][0].update(uri="https://example.invalid/mesh.bin"),
            lambda d:d["nodes"][0].update(translation=[1,0,0]),
            lambda d:d["bufferViews"][1].update(byteOffset=4),
            lambda d:d["accessors"][1].update(count=9999),
            lambda d:d["accessors"][0].update(sparse={}),
            lambda d:d["meshes"][0]["primitives"][0].update(mode=5),
            lambda d:d["meshes"][0]["primitives"][0].update(material=0),
        ):
            doc=json.loads(raw);mutate(doc)
            with self.assertRaises(ValueError):
                parse_gltf(json.dumps(doc).encode(),"gltf")
        for bad in (gltf_fixture()[:-1],b"glTF",gltf_fixture()+b"xxxx"):
            with self.assertRaises(ValueError):
                parse_gltf(bad,"glb")

    def test_model_appearance_and_legacy_defaults(self):
        from forge_site_motion import normalize,render,DEFAULT_APPEARANCE
        config=dict(mode="obj-mesh-viewer",title="Mesh",asset_ids=[],intensity=60,progress=50,duration=1200,obj=OBJ_FIXTURE,description="Actual mesh",authorized=True)
        self.assertEqual(render(None,None,config)[2]["appearance"],DEFAULT_APPEARANCE)
        appearance={"color":"sand","light":"side","ambient":65}
        html,_,metadata=render(None,None,dict(config,appearance=appearance))
        self.assertEqual(metadata["appearance"],appearance)
        self.assertIn('<option value="sand" selected>',html)
        self.assertIn('<option value="side" selected>',html)
        for bad in (dict(appearance,color="url(evil)"),dict(appearance,light=[]),dict(appearance,ambient=True),dict(appearance,ambient=100),dict(appearance,shader="code")):
            with self.assertRaises(ValueError):
                normalize(dict(config,appearance=bad))
