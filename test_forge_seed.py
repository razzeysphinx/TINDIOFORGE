import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_seed import seed
class SeedTests(unittest.TestCase):
    def test_seed_idempotent_without_approval(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        s.auth.create_account("viewer","long-password-2","viewer")
        token=s.auth.login("admin","long-password-1")
        viewer=s.auth.login("viewer","long-password-2")
        with self.assertRaises(PermissionError):
            seed(s,viewer)
        first=seed(s,token)
        self.assertEqual(len(first),6)
        self.assertTrue(all(x["review_status"]=="quarantined" for x in first))
        self.assertTrue(all(x["status"]=="already-registered" for x in seed(s,token)))
        self.assertEqual(len(s.catalog(token)),6)
