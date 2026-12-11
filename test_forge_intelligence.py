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
        self.assertEqual(result["blueprint"]["layout"],"showcase")
        self.assertIn("faq",result["blueprint"]["sections"])
        self.assertIn("Not enabled",next(f["status"] for f in result["requested_features"] if f["id"]=="payment"))
        result=plan(s,t,"name: Example\nindustry: clinic\nitems: Consultation | Treatment\nstyle: minimal")
        self.assertEqual(result["fields"]["items"],["Consultation","Treatment"])
        self.assertEqual(result["blueprint"]["layout"],"minimal")
        ambiguous=plan(s,t,"restaurant retail")
        self.assertIsNone(ambiguous["industry"])
        self.assertIsNone(ambiguous["blueprint"])
