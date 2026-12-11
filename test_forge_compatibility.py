import json,hashlib,unittest
from forge_generate import generate
from forge_registry import Registry
from forge_service import ForgeService
from forge_upstream import Upstream
from forge_compatibility import check
from forge_assembly import assemble
from forge_blueprints import recommend
from test_forge_upstream import blob

class CompatibilityTests(unittest.TestCase):
    def test_manifest_and_static_target(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        rid=s.register(t,"owner/repo","ui","a"*40,"MIT")
        s.review(t,rid,"a"*40,"commercial-reuse","license","review","test",True)
        def reader(path):
            return dict(blob("MIT","LICENSE"),license={"spdx_id":"MIT"}) if "/license?" in path else blob("<p>Safe fixture</p>","card.html")
        i=Upstream(s).import_fragment(t,rid,"a"*40,"card.html","Reviewed fixture",reader)["id"]
        self.assertTrue(check(s,t,[i],[],"split")["compatible"])
        self.assertEqual(recommend(s,t,"clinic")["components"][0]["id"],i)
        files=assemble(s,t,dict(name="Clinic",industry="clinic",description="",items=["Service"],fragment_ids=[i],layout="split"))
        manifest=json.loads(files["DEPENDENCIES.json"])
        self.assertEqual(len(manifest["imported_static_fragments"]),1)
        for entry in manifest["files"]:
            self.assertEqual(entry["sha256"],hashlib.sha256(files[entry["path"]].encode()).hexdigest())
        self.assertEqual(set(x["path"] for x in manifest["files"]),set(files)-{"DEPENDENCIES.json"})
        self.assertEqual(json.loads(generate("Store","retail","",["Item"])["THIRD_PARTY.json"]),[])
        s.review(t,rid,"a"*40,"unknown","license","review","test",False)
        self.assertFalse(check(s,t,[i],[],"grid")["compatible"])
