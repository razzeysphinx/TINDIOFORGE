import base64,hashlib,unittest
from forge_registry import Registry
from forge_service import ForgeService
from forge_upstream import Upstream,sanitize
from forge_assembly import assemble,export_assembled
import io,zipfile

def blob(text,path):
    raw=text.encode()
    return dict(type="file",encoding="base64",content=base64.b64encode(raw).decode(),path=path,sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())

class UpstreamTests(unittest.TestCase):
    def test_import_and_revocation(self):
        registry=Registry(":memory:")
        self.addCleanup(registry.close)
        service=ForgeService(registry)
        for username,role in (("admin","admin"),("viewer","viewer")):
            service.auth.create_account(username,"long-password-1",role)
        token=service.auth.login("admin","long-password-1")
        viewer=service.auth.login("viewer","long-password-1")
        sha="a"*40
        rid=service.register(token,"owner/repo","ui",sha,"MIT")
        upstream=Upstream(service)
        def reader(path):
            if "/license?" in path:
                return dict(blob("MIT license evidence","LICENSE"),license={"spdx_id":"MIT"})
            self.assertTrue(path.endswith("?ref="+sha))
            return blob('<article class="card"><h2>Real source fixture</h2></article>',"card.html")
        args=(rid,sha,"card.html","File review")
        with self.assertRaises(PermissionError):
            upstream.import_fragment(token,*args,reader=reader)
        service.review(token,rid,sha,"commercial-reuse","MIT","reviewed","tested",True)
        with self.assertRaises(PermissionError):
            upstream.import_fragment(viewer,*args,reader=reader)
        result=upstream.import_fragment(token,*args,reader=reader)
        self.assertEqual(result,upstream.import_fragment(token,*args,reader=reader))
        self.assertIn("Real source fixture",upstream.preview(viewer,result["id"])["html"])
        self.assertEqual(len(upstream.list(viewer)),1)
        brief=dict(name="Cafe",industry="restaurant",description="",items=["Coffee"],fragment_ids=[result["id"]])
        self.assertIn("Real source fixture",assemble(service,viewer,brief)["index.html"])
        with zipfile.ZipFile(io.BytesIO(export_assembled(service,viewer,brief))) as z:
            self.assertIn("THIRD_PARTY.json",z.namelist())
            self.assertIn("MIT license evidence",z.read("licenses/"+str(result["id"])+".txt").decode())
        service.review(token,rid,sha,"unknown","revoked","revoked","revoked",False)
        self.assertEqual(upstream.list(viewer),[])
        with self.assertRaises(PermissionError):
            assemble(service,viewer,brief)
        with self.assertRaises(PermissionError):
            upstream.preview(viewer,result["id"])
    def test_unsafe_markup(self):
        for text in ('<script>alert(1)</script>','<img src="https://example.com">','<p onclick="x">x</p>','<p><em>x</p>','<iframe></iframe>','<p style="color:red">x</p>'):
            with self.subTest(text=text),self.assertRaises(ValueError):
                sanitize(text)
        self.assertEqual(sanitize("<p>&lt;script&gt;</p>"),"<p>&lt;script&gt;</p>")

    def test_document_body_only(self):
        source='<!DOCTYPE html><html lang="en"><head><script>alert(1)</script></head><body><p>Content</p></body></html>'
        self.assertEqual(sanitize(source),'<p>Content</p>')
        with self.assertRaises(ValueError):
            sanitize(source.replace('<p>Content</p>','<script>alert(1)</script>'))
