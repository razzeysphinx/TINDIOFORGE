import tempfile,unittest
from pathlib import Path
from forge_registry import Registry
from forge_service import ForgeService

class ThrottleTests(unittest.TestCase):
    def test_persistent_across_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db"
            registry=Registry(path)
            auth=ForgeService(registry).auth
            for _ in range(10):
                auth.throttle()
            registry.close()
            registry=Registry(path)
            self.addCleanup(registry.close)
            auth=ForgeService(registry).auth
            with self.assertRaises(BlockingIOError):
                auth.throttle()
            with registry.db:
                registry.db.execute("UPDATE login_attempt SET attempted_at=0")
            auth.throttle()
