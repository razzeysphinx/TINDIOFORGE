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
        self.assertEqual(len(blocks),32)
        for start in range(0,len(blocks),4):
            result=generate("Business","retail","",["Product"],component_blocks=blocks[start:start+4])
            self.assertEqual(len(json.loads(result["COMPONENTS.json"])),4)
            self.assertEqual(result["index.html"].count('class="forge-component '),4)
        with self.assertRaises(ValueError):
            generate("Business","retail","",["Product"],component_blocks=blocks*2)
        with self.assertRaises(ValueError):
            preview({"component":"unknown","title":"x","rows":[]})

    def test_expanded_templates(self):
        from forge_templates import catalog
        self.assertEqual(len(catalog()),14)
        for row in catalog():
            result=generate("Business","retail","",["Product"],layout=row["id"])
            self.assertIn("Product",result["index.html"])
            qa=json.loads(result["QUALITY.json"])
            self.assertEqual(qa["passed"],qa["total"])
