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
        result=generate("Business","retail","",["Product"],component_blocks=blocks)
        self.assertEqual(len(json.loads(result["COMPONENTS.json"])),4)
        self.assertEqual(result["index.html"].count('class="forge-component '),4)
        with self.assertRaises(ValueError):
            generate("Business","retail","",["Product"],component_blocks=blocks*2)
        with self.assertRaises(ValueError):
            preview({"component":"unknown","title":"x","rows":[]})
