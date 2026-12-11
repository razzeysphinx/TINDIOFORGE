import json,unittest
from forge_design import Designs,tokens,normalize
from forge_registry import Registry
from forge_service import ForgeService
from forge_generate import generate

class DesignTests(unittest.TestCase):
    def test_private_presets_and_tokens(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        for name in ("a","b"):
            service.auth.create_account(name,"long-password-1")
        a=service.auth.login("a","long-password-1")
        b=service.auth.login("b","long-password-1")
        presets=Designs(service)
        design={"font":"editorial","density":"spacious","radius":"soft","motion":"fade"}
        presets.save(a,"Editorial","#115e59",design)
        self.assertEqual(presets.list(b),[])
        self.assertEqual(presets.list(a)[0]["design"],normalize(design))
        result=generate("Cafe","restaurant","",["Coffee"],design=design)
        self.assertEqual(json.loads(result["tokens.json"])["font"],"Georgia,serif")
        self.assertIn("prefers-reduced-motion:no-preference",result["style.css"])
        self.assertIn("Motion: fade",result["DESIGN.md"])
        for bad in ({"font":"url(http://example.com)"},{"motion":"script"},{"unknown":"x"}):
            with self.assertRaises(ValueError):
                tokens("#ffffff",bad)

    def test_typography_and_width(self):
        config={"body_size":"large","heading_size":"display","content_width":"wide"}
        files=generate("Store","retail","",["Item"],design=config)
        values=json.loads(files["tokens.json"])
        self.assertEqual(values["body_size"],"1.125rem")
        self.assertEqual(values["content_width"],"90rem")
        self.assertIn("header h1{font-size:var(--forge-heading_size)}",files["style.css"])
