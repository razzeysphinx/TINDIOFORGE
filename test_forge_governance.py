import unittest
from forge_registry import Registry
from forge_governance import Governance
from forge_policy import Review

class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry(":memory:")
        self.addCleanup(self.registry.close)
        self.rid = self.registry.register("owner/repo","ui","a"*40,"MIT")
        self.gov = Governance(self.registry)
        self.review = Review("commercial-reuse","license","security","tests","admin")
    def test_lifecycle(self):
        self.assertEqual(self.gov.status(self.rid,"a"*40),"quarantined")
        self.gov.decide(self.rid,"a"*40,self.review,True,"admin")
        self.assertEqual(self.gov.status(self.rid,"a"*40),"approved")
        self.registry.register("owner/repo","ui","b"*40,"MIT")
        self.assertEqual(self.gov.status(self.rid,"b"*40),"quarantined")
        self.gov.decide(self.rid,"a"*40,self.review,False,"admin")
        self.assertEqual(self.gov.status(self.rid,"a"*40),"rejected")
    def test_denial(self):
        with self.assertRaises(PermissionError):
            self.gov.decide(self.rid,"a"*40,self.review,True,"viewer")
        with self.assertRaises(ValueError):
            self.gov.decide(self.rid,"a"*40,Review("unknown","","","","admin"),True,"admin")
        self.assertEqual(self.gov.status(self.rid,"a"*40),"quarantined")
