import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_business_presets import BusinessPresets

class BusinessPresetTests(unittest.TestCase):
    def test_booking_and_cart_presets_are_private_and_catalog_validated(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        for name in ("a","b"):
            service.auth.create_account(name,"long-password-123")
        a=service.auth.login("a","long-password-123")
        b=service.auth.login("b","long-password-123")
        p=BusinessPresets(service)
        settings={"slot_capacity":3,"providers":{"Provider":{"capacity":1,"services":["Consult"]}}}
        i=p.save(a,"Booking","clinic",["Consult"],settings,None)["id"]
        self.assertEqual(p.list(b),[])
        self.assertEqual(p.read(a,i,"clinic",["Consult"])["business_settings"]["providers"],settings["providers"])
        for industry,items in (("salon",["Consult"]),("clinic",["Other"]),("clinic",["Consult","Other"])):
            with self.assertRaises(ValueError):
                p.read(a,i,industry,items)
        with self.assertRaises(LookupError):
            p.read(b,i,"clinic",["Consult"])
        with self.assertRaises(ValueError):
            p.save(b,"Booking","clinic",["Consult"],settings,None,i,1)
        cart={"currency":"PHP","variants":[{"sku":"shirt-blue","item":"Shirt","label":"Blue","price_minor":49900,"stock":10}]}
        j=p.save(a,"Cart","retail",["Shirt"],{},cart)["id"]
        self.assertEqual(p.read(a,j,"retail",["Shirt"])["commerce"],cart)
        with self.assertRaises(ValueError):
            p.save(a,"Invalid","retail",["Shirt"],{"stock":{"Shirt":5}},cart)
        self.assertEqual(p.save(a,"Cart","retail",["Shirt"],{},cart,j,1)["revision"],2)
        with self.assertRaises(ValueError):
            p.remove(a,j,1)
        with self.assertRaises(ValueError):
            p.remove(b,j,2)
        p.remove(a,j,2)
        self.assertEqual(len(p.list(a)),1)
