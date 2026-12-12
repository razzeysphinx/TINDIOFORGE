import json,unittest
from forge_quality import audit
from forge_generate import generate
from forge_registry import Registry
from forge_service import ForgeService
from forge_versions import Versions

class QualityVersionsTests(unittest.TestCase):
    def test_quality(self):
        files=generate("Demo","restaurant","",["Coffee"])
        result=json.loads(files["QUALITY.json"])
        self.assertEqual(result["passed"],result["total"])
        files["index.html"]=files["index.html"].replace("</main>",'<script>bad</script></main>')
        self.assertLess(audit(files)["passed"],audit(files)["total"])
    def test_activation_rollback(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        rid=service.register(token,"owner/repo","ui","a"*40,"MIT")
        service.register(token,"owner/repo","ui","b"*40,"MIT")
        versions=Versions(service)
        for sha in ("a"*40,"b"*40):
            with self.assertRaises(PermissionError):
                versions.activate(token,rid,sha)
            service.review(token,rid,sha,"commercial-reuse","MIT","checked","tested",True)
            versions.activate(token,rid,sha)
        self.assertEqual(versions.active(rid),"b"*40)
        versions.activate(token,rid,"a"*40)
        self.assertEqual(versions.manifest(token,rid,"a"*40)["active_sha"],"a"*40)
        self.assertEqual(len(versions.manifest(token,rid,"a"*40)["reviews"]),1)
        service.review(token,rid,"a"*40,"unknown","revoked","revoked","revoked",False)
        self.assertIsNone(versions.active(rid))

    def test_explicit_labels_and_hidden_controls(self):
        from forge_quality import Inspect
        for html,expected in (
            ('<label for="x">Name</label><input id="x">',True),
            ('<input id="x"><label for="x">Name</label>',True),
            ('<label for="other">Name</label><input id="x">',False),
            ('<p>Name</p><input id="x">',False),
            ('<span id="caption">Name</span><input aria-labelledby="caption">',True),
            ('<input aria-labelledby="absent">',False),
            ('<input type="hidden" name="token">',True),
            ('<label>Name<input></label>',True),
        ):
            with self.subTest(html=html):
                parser=Inspect()
                parser.feed(html)
                self.assertEqual(parser.labelled_controls(),expected)

    def test_static_link_names(self):
        from forge_quality import Inspect
        for html,expected in (
            ('<a href="#main"><span>Skip to content</span></a>',True),
            ('<a href="#main"> </a>',False),
            ('<a href="#main" aria-label="Go to content"></a>',True),
            ('<a href="#main"><img alt="Home"></a>',True),
            ('<a href="#main" aria-labelledby="missing"></a>',False),
            ('<span id="home">Home</span><a href="#main" aria-labelledby="home"></a>',True),
        ):
            with self.subTest(html=html):
                parser=Inspect()
                parser.feed(html)
                self.assertEqual(parser.named_links(),expected)
