
import json,unittest
from forge_generate import generate
from forge_framework import adapt,source
class FrameworkTests(unittest.TestCase):
    def test_source_tree_and_manifest(self):
        files=generate("Cafe <script>","restaurant","Description",["Coffee"],pages=[{"slug":"team","title":"Team","body":"Real team"}])
        for target in ("react","vue","tailwind","next","react-client","vue-client","next-client"):
            result=adapt(files,target)
            data=json.loads(result["framework/pages.json"])
            self.assertEqual(set(data["pages"]),{"index.html","team.html"})
            self.assertEqual(data["pages"]["index.html"]["nodes"][0]["tag"],"header")
            self.assertIn("framework/LICENSE-"+target+".txt",result)
            self.assertIn("framework/build.mjs",result)
            self.assertEqual(result["index.html"],files["index.html"])
        with self.assertRaises(ValueError):
            source("<html><body><script>bad</script></body></html>")

    def test_client_public_data_minimization(self):
        config={"currency":"PHP","variants":[{"sku":"red","item":"Coffee","label":"Red","price_minor":49900,"stock":37}]}
        files=generate("Cafe","retail","",["Coffee"],commerce=config)
        for target in ("react-client","vue-client","next-client"):
            result=adapt(files,target)
            public=json.loads(result["framework/public-project.json"])
            self.assertEqual(public["commerce"]["variants"],[{"sku":"red","item":"Coffee","label":"Red","price_minor":49900}])
            self.assertEqual(public["items"],["Coffee"])
            self.assertNotIn("stock",public["commerce"]["variants"][0])
            hidden=adapt(generate("Cafe","retail","",["Coffee"],commerce=config,sections=["catalog"]),target)
            self.assertIsNone(json.loads(hidden["framework/public-project.json"])["commerce"])
            self.assertIn("framework/client-helpers.js",result)
            blank=adapt(generate("Cafe","retail","",["Coffee"],sections=[]),target)
            self.assertEqual(json.loads(blank["framework/public-project.json"])["items"],[])

    def test_next_client_uses_existing_pinned_build_stack(self):
        files=adapt(generate("Cafe","retail","",["Coffee"]), "next-client")
        dependencies=json.loads(files["framework/package.json"])["dependencies"]
        self.assertEqual(dependencies,{"next":"16.5.1","react":"19.3.1","react-dom":"19.3.1","esbuild":"0.25.12"})
        for name in ("framework/LICENSE-next-client.txt","framework/LICENSE-react.txt","framework/LICENSE-esbuild.txt","framework/next.config.mjs","framework/pages/index.js","framework/client.jsx","framework/client-helpers.js"):
            self.assertIn(name,files)
        self.assertIn("forge-next-client.js",files["server.py"])
