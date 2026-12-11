import io,json,zipfile,unittest
from forge_generate import generate,export
from forge_pages import preview_navigation
class PagesTests(unittest.TestCase):
    def test_pages_and_navigation(self):
        pages=[{"slug":"about","title":"About & team","body":"First paragraph\n<script>safe text</script>"}]
        files=generate("Business","retail","",["Item"],pages=pages)
        self.assertIn('href="about.html"',files["index.html"])
        self.assertIn('href="index.html"',files["about.html"])
        self.assertIn('aria-current="page"',files["about.html"])
        self.assertIn("&lt;script&gt;",files["about.html"])
        self.assertNotIn("<script>",files["about.html"])
        report=json.loads(files["QUALITY.json"])
        self.assertEqual(report["passed"],report["total"])
        self.assertEqual(len(report["pages"]),2)
        self.assertNotIn('href="index.html"',preview_navigation(files["about.html"]))
        with zipfile.ZipFile(io.BytesIO(export(name="Business",industry="retail",description="",items=["Item"],pages=pages))) as archive:
            self.assertIn("about.html",archive.namelist())
        for slug in ("../secret","index","UPPER","a/b","request"):
            with self.assertRaises(ValueError):
                generate("Business","retail","",["Item"],pages=[dict(pages[0],slug=slug)])

    def test_page_specific_components_metadata_and_navigation(self):
        page={"slug":"services","title":"Services","body":"Actual information","nav_label":"Our services","description":'Description "<script>"',"show_in_nav":True,"component_blocks":[{"component":"feature-grid","title":"Features","rows":[{"label":"Feature","value":"Actual detail"}]}],"canvas":[{"key":"body","span":"half"},{"key":"component:0","span":"half"}]}
        hidden={"slug":"terms","title":"Terms","body":"Local terms","show_in_nav":False}
        files=generate("Business","retail","",["Item"],pages=[page,hidden])
        self.assertIn("Our services",files["index.html"])
        self.assertNotIn('href="terms.html"',files["index.html"])
        self.assertIn("Features",files["services.html"])
        self.assertIn('data-forge-block="component:0"',files["services.html"])
        self.assertIn('&quot;&lt;script&gt;&quot;',files["services.html"])
        self.assertIn(".forge-canvas-item",files["style.css"])
        self.assertIn("terms.html",files)
        for bad in (dict(page,show_in_nav="false"),dict(page,canvas=[{"key":"body","span":"full"}])):
            with self.assertRaises(ValueError):
                generate("Business","retail","",["Item"],pages=[bad])
