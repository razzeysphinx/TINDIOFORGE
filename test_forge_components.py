import unittest,json
from forge_components import catalog,preview
from forge_generate import generate

class ComponentTests(unittest.TestCase):
    def test_configurable_components(self):
        blocks=[]
        for item in catalog():
            block=dict(component=item["id"],title="<script>",rows=[{"label":"Label","value":"<img>"}])
            blocks.append(block)
            result=preview(block)
            self.assertIn("&lt;script&gt;",result["html"])
            self.assertNotIn("<img>",result["html"])
        self.assertEqual(len(blocks),48)
        for start in range(0,len(blocks),4):
            result=generate("Business","retail","",["Product"],component_blocks=blocks[start:start+4])
            self.assertEqual(len(json.loads(result["COMPONENTS.json"])),4)
            self.assertEqual(result["index.html"].count('class="forge-component '),4)
        with self.assertRaises(ValueError):
            generate("Business","retail","",["Product"],component_blocks=blocks*2)
        with self.assertRaises(ValueError):
            preview({"component":"unknown","title":"x","rows":[]})

    def test_new_semantic_patterns(self):
        for component,marker in (("preparation-checklist",'<ul class="forge-checklist">'),("safety-notices",'<div class="forge-callout">')):
            html=preview(dict(component=component,title="Guide",rows=[dict(label="<unsafe>",value="Actual instructions")]))["html"]
            self.assertIn(marker,html)
            self.assertIn("&lt;unsafe&gt;",html)
            self.assertNotIn("<unsafe>",html)
            self.assertNotIn("<input",html)

    def test_expanded_templates(self):
        from forge_templates import catalog
        self.assertEqual(len(catalog()),22)
        for row in catalog():
            result=generate("Business","retail","",["Product"],layout=row["id"])
            self.assertIn("Product",result["index.html"])
            qa=json.loads(result["QUALITY.json"])
            self.assertEqual(qa["passed"],qa["total"])

    def test_private_component_presets_are_independent_snapshots(self):
        from forge_registry import Registry
        from forge_service import ForgeService
        from forge_components import ComponentPresets
        from forge_projects import Projects
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for username in ("owner","other"):
            s.auth.create_account(username,"long-password-123")
        a=s.auth.login("owner","long-password-123")
        b=s.auth.login("other","long-password-123")
        presets=ComponentPresets(s)
        block={"component":"feature-grid","title":"Original","rows":[{"label":"Actual","value":"Detail"}]}
        saved=presets.save(a,"Reusable",block)
        self.assertEqual(presets.list(b),[])
        copied=presets.list(a)[0]["block"]
        projects=Projects(s)
        projects.save(a,dict(name="Shop",industry="retail",description="",items=["Item"],component_blocks=[copied]))
        for actor in (b,a):
            revision=1 if actor==b else 0
            with self.assertRaises(ValueError):
                presets.save(actor,"Changed",block,saved["id"],revision)
        with self.assertRaises(ValueError):
            presets.remove(b,saved["id"],1)
        changed=dict(block,title="Updated")
        self.assertEqual(presets.save(a,"Reusable",changed,saved["id"],1)["revision"],2)
        with self.assertRaises(ValueError):
            presets.remove(a,saved["id"],1)
        presets.remove(a,saved["id"],2)
        self.assertEqual(presets.list(a),[])
        self.assertEqual(projects.list(a)[0]["brief"]["component_blocks"],[block])
