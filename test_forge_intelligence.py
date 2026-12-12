import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_intelligence import plan
class IntelligenceTests(unittest.TestCase):
    def test_clinic_plan_without_invented_facts(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("viewer","long-password-1")
        t=s.auth.login("viewer","long-password-1")
        result=plan(s,t,"Build a premium aesthetic clinic website with appointment booking, payments, FAQ and reminders.")
        self.assertEqual(result["industry"],"clinic")
        self.assertEqual(result["fields"]["name"],"")
        self.assertEqual(result["fields"]["items"],[])
        self.assertEqual(result["fields"]["name"],"")
        self.assertEqual(result["blueprint"]["layout"],"showcase")
        self.assertIn("faq",result["blueprint"]["sections"])
        self.assertIn("Not enabled",next(f["status"] for f in result["requested_features"] if f["id"]=="payment"))
        result=plan(s,t,"name: Example\nindustry: clinic\nitems: Consultation | Treatment\nstyle: minimal")
        self.assertEqual(result["fields"]["items"],["Consultation","Treatment"])
        self.assertEqual(result["blueprint"]["layout"],"minimal")
        for name in ("editorial duet","service workbench","catalog workshop"):
            result=plan(s,t,"industry: clinic\nstyle: "+name)
            self.assertEqual(result["blueprint"]["layout"],name.replace(" ","-"))
        selected=plan(s,t,"industry: clinic\nlayout: request-atrium\nstyle: premium")
        self.assertEqual(selected["blueprint"]["layout"],"request-atrium")
        for invalid in ("layout: unknown","layout: grid\nlayout: compact"):
            with self.assertRaises(ValueError):
                plan(s,t,"industry: clinic\n"+invalid)
        ambiguous=plan(s,t,"restaurant retail")
        self.assertIsNone(ambiguous["industry"])
        self.assertIsNone(ambiguous["blueprint"])

    def test_extended_profiles_are_classified_without_invented_facts(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("viewer","long-password-1")
        t=s.auth.login("viewer","long-password-1")
        for phrase,expected in (("freight forwarding","logistics"),("manufacturing","manufacturing"),("software as a service","saas"),("government information","public-services")):
            result=plan(s,t,"Build a website for "+phrase)
            self.assertEqual(result["industry"],expected)
            self.assertEqual(result["fields"]["items"],[])
            self.assertEqual(result["fields"]["name"],"")

    def test_current_capability_disclosure(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("viewer","long-password-1")
        t=s.auth.login("viewer","long-password-1")
        result=plan(s,t,"industry: retail\nOnline store with customer account, inventory, multiple pages, React and animation")
        features={x["id"]:x["status"] for x in result["requested_features"]}
        for key in ("commerce","accounts","inventory","multipage","framework","media"):
            self.assertIn(key,features)
        self.assertIn("no email verification",features["accounts"])
        self.assertIn("not a full SPA",features["framework"])
        estimate=plan(s,t,"industry: retail\nBuild a quote calculator")
        feature=next(row["status"] for row in estimate["requested_features"] if row["id"]=="estimate")
        self.assertIn("quantity pricing tiers",feature)
        self.assertIn("up to four",feature)
        self.assertIn("no order or payment",feature)
        self.assertIn("fee-disclosures",[row["id"] for row in estimate["blueprint"]["first_party_components"]])
        self.assertTrue(any("actual estimate unit rates" in question for question in estimate["questions"]))

    def test_industry_specific_recommendations(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("viewer","long-password-1")
        t=s.auth.login("viewer","long-password-1")
        result=plan(s,t,"industry: retail\nOnline store with customer account and inventory")
        suggestions=result["blueprint"]["first_party_components"]
        ids=[row["id"] for row in suggestions]
        self.assertIn("return-policy",ids)
        self.assertIn("support-directory",ids)
        self.assertEqual(len(ids),len(set(ids)))
        self.assertLessEqual(len(ids),8)
        self.assertIn("Variant prices and stock",result["questions"])
        clinic=plan(s,t,"industry: clinic\nClinic with appointment booking and customer account")
        self.assertEqual(clinic["blueprint"]["layout"],"minimal")
        self.assertIn("booking-preparation",[x["id"] for x in clinic["blueprint"]["first_party_components"]])
        self.assertNotIn("return-policy",[x["id"] for x in clinic["blueprint"]["first_party_components"]])
        self.assertEqual(result["fields"]["items"],[])
