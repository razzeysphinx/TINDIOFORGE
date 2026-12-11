import unittest
import tempfile
from pathlib import Path
from forge_registry import Registry

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "registry.db"
        self.registry = Registry(self.path)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.registry.close)

    def test_duplicate_and_versions(self):
        a = self.registry.register("Owner/Repo", "ui", "a"*40, "MIT")
        b = self.registry.register("owner/repo", "ui", "a"*40, "MIT")
        self.assertEqual(a,b)
        self.assertEqual(len(self.registry.search()),1)
        self.registry.register("owner/repo","ui","b"*40,"MIT")
        self.assertEqual(len(self.registry.search("REPO")),2)

    def test_conflicting_license(self):
        self.registry.register("owner/repo","ui","a"*40,"MIT")
        with self.assertRaises(ValueError):
            self.registry.register("owner/repo","ui","a"*40,"Apache-2.0")
        self.assertEqual(self.registry.search()[0][3],"MIT")

    def test_invalid_inputs(self):
        for name,sha in [("https://example.com","a"*40),("owner/repo","main")]:
            with self.assertRaises(ValueError):
                self.registry.register(name,"ui",sha,"MIT")
        self.assertEqual(self.registry.search(),[])

    def test_persistence(self):
        self.registry.register("owner/repo","ui","a"*40,"MIT")
        other = Registry(self.path)
        try:
            self.assertEqual(len(other.search()),1)
            self.assertEqual(other.search("' OR 1=1 --"),[])
        finally:
            other.close()

if __name__ == "__main__":
    unittest.main()
