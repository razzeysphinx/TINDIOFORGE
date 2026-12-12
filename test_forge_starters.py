
import unittest
from forge_starters import catalog
from forge_audit_catalog import catalog as audited,register
from forge_generate import generate
from forge_registry import Registry
from forge_service import ForgeService
class StarterTests(unittest.TestCase):
    def test_every_recipe_generates(self):
        self.assertEqual(len(catalog()),16)
        for row in catalog():
            files=generate("Actual name",row["industry"],"",["Actual item"],layout=row["layout"],accent=row["accent"],design=row["design"],sections=row["sections"])
            self.assertIn("Actual name",files["index.html"])
            self.assertEqual(len(row["suggested_components"]),5)
            self.assertEqual(len({c["id"] for c in row["suggested_components"]}),5)
            self.assertEqual(len(row["suggested_pages"]),3)
            self.assertEqual(len({p["slug"] for p in row["suggested_pages"]}),3)
            pages=[]
            for guide in row["suggested_pages"]:
                self.assertEqual(set(guide),{"slug","title","content_prompt"})
                pages.append(dict(slug=guide["slug"],title=guide["title"],body="Authored fixture details"))
            exported=generate("Actual name",row["industry"],"",["Actual item"],pages=pages)
            for guide in row["suggested_pages"]:
                self.assertIn("Authored fixture details",exported[guide["slug"]+".html"])
                self.assertNotIn(guide["content_prompt"],exported[guide["slug"]+".html"])
    def test_catalog_does_not_autoapprove(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        self.assertEqual(len(audited()),21)
        self.assertEqual(len({r["id"] for r in audited()}),21)
        self.assertEqual(sum(r['decision']=='candidate' for r in audited()),1)
        result=register(s,t,"semantic-document")
        self.assertEqual(result["status"],"quarantined")
        self.assertEqual(register(s,t,"semantic-document")["resource_id"],result["resource_id"])
        with self.assertRaises(ValueError):
            register(s,t,"recipe-structure")
        for record in ("explicit-form-labels","unlabelled-form","document-landmarks","image-alternative-comparison","generic-link-text","descriptive-link-text","visual-heading-antipattern","long-image-description","table-styling-reference","native-post-form","get-form-antipattern","external-post-form","validation-alert-reference","keyboard-hover-reference"):
            with self.assertRaises(ValueError):
                register(s,t,record)
