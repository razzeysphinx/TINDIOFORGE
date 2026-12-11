import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_collections import Collections

class CollectionTests(unittest.TestCase):
    def test_isolation_and_duplicates(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        service.auth.create_account("viewer","long-password-2")
        a=service.auth.login("admin","long-password-1")
        b=service.auth.login("viewer","long-password-2")
        rid=service.register(a,"owner/repo","ui","a"*40,"MIT")
        c=Collections(service)
        c.add(a,"Favorites",rid,"a"*40)
        c.add(a,"Favorites",rid,"a"*40)
        self.assertEqual(len(c.list(a)),1)
        self.assertEqual(c.list(b),[])
        c.remove(b,"Favorites",rid,"a"*40)
        self.assertEqual(len(c.list(a)),1)
        c.remove(a,"Favorites",rid,"a"*40)
        self.assertEqual(c.list(a),[])
