import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_blueprints import recommend

class BlueprintTests(unittest.TestCase):
    def test_industry_recommendations(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        for industry,label in (("restaurant","Menu"),("clinic","Services"),("retail","Products")):
            result=recommend(service,token,industry)
            self.assertEqual(result["catalog_label"],label)
            self.assertEqual(len(result["first_party_components"]),5)
            self.assertTrue(result["required_business_information"])
            self.assertEqual(len({row["id"] for row in result["first_party_components"]}),5)
        with self.assertRaises(ValueError):
            recommend(service,token,"unknown")
        with self.assertRaises(PermissionError):
            recommend(service,"invalid","clinic")
