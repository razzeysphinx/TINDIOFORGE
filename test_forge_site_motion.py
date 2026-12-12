
import unittest,json
from forge_registry import Registry
from forge_service import ForgeService
from forge_media import Media
from forge_assembly import assemble
from forge_quality import audit
from forge_site_motion import MODES,SCRIPT
OBJ_FIXTURE='v 0 0 0\nv 2 0 0\nv 0 1 0\nv 0 0 1\nf 1 2 3\nf 1 2 4\nf 1 3 4\nf 2 3 4'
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
            result=assemble(s,t,brief)
            self.assertIn(SCRIPT,result)
            self.assertEqual(json.loads(result["CANVAS_MOTION.json"])["mode"],mode)
            if mode in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"}:
                self.assertIn("WebGL shader",json.loads(result["CANVAS_MOTION.json"])["runtime"])
                self.assertIn("gl.drawArrays",result[SCRIPT])
            self.assertEqual(audit(result)["passed"],audit(result)["total"])
            if mode!="obj-mesh-viewer":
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
