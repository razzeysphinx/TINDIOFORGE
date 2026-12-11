import unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_resource_preview import preview

class PreviewTests(unittest.TestCase):
    def test_approval_gate(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        service.auth.create_account("admin","long-password-1","admin")
        token=service.auth.login("admin","long-password-1")
        sha="a"*40
        rid=service.register(token,"owner/repo","<script>",sha,"MIT")
        with self.assertRaises(PermissionError):
            preview(service,token,rid,sha)
        service.review(token,rid,sha,"commercial-reuse","MIT","reviewed","tested",True)
        result=preview(service,token,rid,sha)
        self.assertIn("&lt;script&gt;",result["html"])
        self.assertNotIn("<script>",result["html"])
        service.review(token,rid,sha,"unknown","MIT","reviewed","tested",False)
        with self.assertRaises(PermissionError):
            preview(service,token,rid,sha)
