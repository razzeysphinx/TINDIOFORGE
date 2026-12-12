
import unittest,json
from forge_registry import Registry
from forge_service import ForgeService
from forge_media import Media
from forge_assembly import assemble
from forge_quality import audit
from forge_site_motion import MODES,SCRIPT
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
            result=assemble(s,t,brief)
            self.assertIn(SCRIPT,result)
            self.assertEqual(json.loads(result["CANVAS_MOTION.json"])["mode"],mode)
            if mode in {"shader-ripple","shader-mosaic","textured-cube","product-carousel-3d"}:
                self.assertIn("WebGL shader",json.loads(result["CANVAS_MOTION.json"])["runtime"])
                self.assertIn("gl.drawArrays",result[SCRIPT])
            self.assertEqual(audit(result)["passed"],audit(result)["total"])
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
