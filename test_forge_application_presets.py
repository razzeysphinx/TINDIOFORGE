import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_application_presets import ApplicationPresets
from forge_application import normalize
from test_forge_application import CONFIG

class ApplicationPresetTests(unittest.TestCase):
    def test_private_presets_copy_only_compatible_catalogs(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-123")
        a=s.auth.login("a","long-password-123")
        b=s.auth.login("b","long-password-123")
        presets=ApplicationPresets(s)
        created=presets.save(a,"Pricing",CONFIG,["Coffee"])
        i=created["id"]
        self.assertEqual(presets.list(b),[])
        self.assertEqual(presets.read(a,i,["Coffee","Tea"])["application"],normalize(CONFIG,["Coffee"]))
        with self.assertRaises(ValueError):
            presets.read(a,i,["Tea"])
        with self.assertRaises(LookupError):
            presets.read(b,i,["Coffee"])
        with self.assertRaises(ValueError):
            presets.save(b,"Other",CONFIG,["Coffee"],i,1)
        changed=presets.save(a,"Pricing",dict(CONFIG,title="Changed"),["Coffee"],i,1)
        self.assertEqual(changed["revision"],2)
        with self.assertRaises(ValueError):
            presets.remove(a,i,1)
        with self.assertRaises(ValueError):
            presets.remove(b,i,2)
        presets.remove(a,i,2)
        self.assertEqual(presets.list(a),[])
