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

    def test_navigation_metadata_validation_and_order(self):
        from forge_pages import normalize_navigation
        rows=[{"slug":"contact","nav_label":" Contact us ","show_in_nav":True},{"slug":"team","nav_label":"Team","show_in_nav":False}]
        checked=normalize_navigation(rows)
        self.assertEqual(checked[0]["nav_label"],"Contact us")
        pages=[dict(r,title=r["slug"],body="Authored body") for r in checked]
        files=generate("Business","retail","",["Item"],pages=pages)
        self.assertIn("Contact us",files["index.html"])
        self.assertNotIn('href="team.html"',files["index.html"])
        self.assertIn("team.html",files)
        for bad in ([rows[0],rows[0]],[dict(rows[0],slug="../secret")],[dict(rows[0],show_in_nav="false")],[dict(rows[0],nav_label="x"*61)],[dict(rows[0],href="https://example.invalid")],None):
            with self.assertRaises(ValueError):
                normalize_navigation(bad)
