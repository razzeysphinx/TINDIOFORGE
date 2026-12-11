import io
import unittest
import zipfile
from forge_generate import generate,export

class GeneratorTests(unittest.TestCase):
    def test_three_industries(self):
        for industry,heading in [("restaurant","Menu"),("clinic","Services"),("retail","Products")]:
            with self.subTest(industry=industry):
                with zipfile.ZipFile(io.BytesIO(export(name="Example",industry=industry,description="Local business",items=["Item"]))) as z:
                    self.assertIsNone(z.testzip())
                    self.assertIn("DESIGN.md",z.namelist())
                    self.assertIn(heading,z.read("index.html").decode())
    def test_escape_and_validation(self):
        files=generate("<script>","retail","<img>",["<b>"])
        self.assertNotIn("<script>",files["index.html"])
        self.assertIn("&lt;b&gt;",files["index.html"])
        with self.assertRaises(ValueError):
            generate("Example","retail","",[],accent="red;}")
        with self.assertRaises(ValueError):
            generate("Example","unknown","",[])

    def test_blank_start_and_custom_component(self):
        files=generate("Blank","retail","",[],sections=[],canvas=[])
        self.assertIn('<main class="forge-canvas"></main>',files["index.html"])
        self.assertNotIn("Products",files["index.html"])
        block={"component":"feature-grid","title":"Custom","rows":[{"label":"Feature","value":"Detail"}]}
        files=generate("Blank","retail","",[],sections=[],component_blocks=[block],canvas=[{"key":"component:0","span":"full"}])
        self.assertIn("Custom",files["index.html"])
