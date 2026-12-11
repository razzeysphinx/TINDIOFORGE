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
