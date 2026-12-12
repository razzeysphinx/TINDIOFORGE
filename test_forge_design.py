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

    def test_palette_heading_and_line_height(self):
        from forge_design import PALETTES
        def luminance(color):
            channels=[int(color[i:i+2],16)/255 for i in (1,3,5)]
            return sum(weight*(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c,weight in zip(channels,(.2126,.7152,.0722)))
        for palette,(foreground,background,link) in PALETTES.items():
            for color in (foreground,link):
                self.assertGreaterEqual((luminance(background)+.05)/(luminance(color)+.05),4.5)
            files=generate("Store","retail","",["Item"],design={"palette":palette,"heading_font":"editorial","line_height":"relaxed"})
            values=json.loads(files["tokens.json"])
            self.assertEqual(values["foreground"],foreground)
            self.assertEqual(values["background"],background)
            self.assertEqual(values["link"],link)
            self.assertEqual(values["line_height"],"1.85")
            self.assertEqual(values["heading_font"],"Georgia,serif")
            self.assertIn("font-family:var(--forge-heading_font)",files["style.css"])
        for bad in ({"palette":"#fff"},{"heading_font":"url(evil)"},{"line_height":"100"}):
            with self.assertRaises(ValueError):
                normalize(bad)
        self.assertEqual(tokens("#115e59")["background"],"#ffffff")
