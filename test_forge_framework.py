
import json,unittest
from forge_generate import generate
from forge_framework import adapt,source
class FrameworkTests(unittest.TestCase):
    def test_source_tree_and_manifest(self):
        files=generate("Cafe <script>","restaurant","Description",["Coffee"],pages=[{"slug":"team","title":"Team","body":"Real team"}])
        for target in ("react","vue","tailwind","next","react-client"):
            result=adapt(files,target)
            data=json.loads(result["framework/pages.json"])
            self.assertEqual(set(data["pages"]),{"index.html","team.html"})
            self.assertEqual(data["pages"]["index.html"]["nodes"][0]["tag"],"header")
            self.assertIn("framework/LICENSE-"+target+".txt",result)
            self.assertIn("framework/build.mjs",result)
            self.assertEqual(result["index.html"],files["index.html"])
        with self.assertRaises(ValueError):
            source("<html><body><script>bad</script></body></html>")
