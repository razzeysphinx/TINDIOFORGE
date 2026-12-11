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
            self.assertEqual(recommend(service,token,industry)["catalog_label"],label)
        with self.assertRaises(ValueError):
            recommend(service,token,"unknown")
        with self.assertRaises(PermissionError):
            recommend(service,"invalid","clinic")
