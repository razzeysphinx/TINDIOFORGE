import json,unittest
from urllib.error import HTTPError
from forge_registry import Registry
from forge_service import ForgeService
from forge_inventory import Inventory
from forge_vulnerabilities import Vulnerabilities
from forge_versions import Versions
from forge_lockfiles import parse_npm
from test_forge_upstream import blob

class LockfileTests(unittest.TestCase):
    def test_pinned_lockfile_sbom_advisory_gate(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        rid=s.register(t,"owner/repo","ui","a"*40,"MIT")
        inv=Inventory(s)
        def reader(path):
            if "package-lock.json" in path:
                return blob(json.dumps({"lockfileVersion":3,"packages":{"":{},"node_modules/example":{"version":"1.0.0"},"node_modules/example/node_modules/lodash":{"version":"4.17.20"},"node_modules/local":{"link":True}}}),"package-lock.json")
            if "package.json" in path:
                return blob('{"dependencies":{"example":"^1"}}',"package.json")
            raise HTTPError(path,404,"missing",{},None)
        inv.scan(t,rid,"a"*40,reader)
        lock=inv.lockfile(t,rid,"a"*40,reader)
        self.assertEqual(len(lock["packages"]),2)
        self.assertEqual(len(lock["unresolved"]),1)
        self.assertEqual(len(inv.sbom(t,rid,"a"*40)["components"]),2)
        inv.scan(t,rid,"a"*40,reader)
        self.assertEqual(inv.sbom(t,rid,"a"*40)["bomFormat"],"CycloneDX")
        s.review(t,rid,"a"*40,"commercial-reuse","license","review","test",True)
        def osv(queries):
            self.assertEqual([q["package"]["name"] for q in queries],["example","lodash"])
            return {"results":[{},{"vulns":[{"id":"TEST-ADVISORY"}]}]}
        report=Vulnerabilities(s).scan(t,rid,"a"*40,osv)
        self.assertEqual(report["matches"],1)
        self.assertEqual(report["lockfile_sha256"],lock["sha256"])
        self.assertEqual(Versions(s).manifest(t,rid,"a"*40)["security"]["status"],"advisories-found")
        self.assertEqual(s.governance.status(rid,"a"*40),"approved")
        with self.assertRaises(ValueError):
            s.review(t,rid,"a"*40,"commercial-reuse","license","review","test",True)
        s.review(t,rid,"a"*40,"unknown","license","review","test",False)
        self.assertEqual(s.governance.status(rid,"a"*40),"rejected")
    def test_pinned_inventory_comparison_distinguishes_missing_evidence(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        token=s.auth.login("admin","long-password-1")
        first,second="a"*40,"b"*40
        rid=s.register(token,"owner/repo","ui",first,"MIT")
        s.register(token,"owner/repo","ui",second,"MIT")
        inv=Inventory(s)
        def reader(path):
            if "/package-lock.json?" in path:
                packages={"":{},"node_modules/a":{"version":"1.0.0"},"node_modules/old":{"version":"2.0.0"}} if path.endswith(first) else {"":{},"node_modules/a":{"version":"2.0.0"},"node_modules/new":{"version":"1.0.0"},"node_modules/local":{"link":True}}
                return blob(json.dumps({"lockfileVersion":3,"packages":packages}),"package-lock.json")
            if "/go.mod?" in path:
                return blob("module github.com/example/project\nrequire github.com/example/lib v1.2.3\n","go.mod")
            raise HTTPError(path,404,"missing",{},None)
        for sha in (first,second):
            inv.scan(token,rid,sha,reader)
            inv.lockfile(token,rid,sha,reader)
        inv.go_manifest(token,rid,first,reader)
        report=inv.compare(token,rid,first,second)
        lock,go=report["sources"]
        self.assertEqual(lock["to_unresolved"],1)
        self.assertEqual([(row["name"],row["change"]) for row in lock["changes"]],[("a","version-set-changed"),("new","added-to-evidence"),("old","absent-from-evidence")])
        self.assertEqual(go["status"],"not-comparable")
        self.assertNotIn("changes",go)
        self.assertEqual(inv.compare(token,rid,first,first)["sources"][0]["changes"],[])
        with self.assertRaises(ValueError):
            inv.compare(token,rid,first,"c"*40)
        with self.assertRaises(ValueError):
            inv.compare(token,True,first,second)

    def test_unsupported_and_invalid(self):
        with self.assertRaises(ValueError):
            parse_npm('{"lockfileVersion":1}')
        result=parse_npm('{"lockfileVersion":2,"packages":{"node_modules/alias":{"name":"different","version":"1.0.0"},"node_modules/remote":{"version":"1.0.0","resolved":"https://example.org/x"}}}')
        self.assertFalse(result["packages"])
        self.assertEqual(len(result["unresolved"]),2)

    def test_dependency_edges_and_python_registry_lock(self):
        from forge_lockfiles import parse_pipfile,sbom
        from forge_vulnerabilities import extract
        lock=parse_npm(json.dumps({"lockfileVersion":3,"packages":{"":{"dependencies":{"a":"^1"}},"node_modules/a":{"version":"1.0.0","dependencies":{"b":"^2"}},"node_modules/a/node_modules/b":{"version":"2.0.0"},"node_modules/b":{"version":"3.0.0"}}}))
        self.assertIn({"from":"node_modules/a","to":"node_modules/a/node_modules/b","group":"dependencies"},lock["edges"])
        py=parse_pipfile(json.dumps({"_meta":{"pipfile-spec":6,"sources":[{"name":"pypi","url":"https://pypi.org/simple","verify_ssl":True}]},"default":{"Django":{"version":"==4.2.1"},"private":{"version":"==1.0","index":"other"},"gitpkg":{"git":"https://example.org/x","version":"==1.0"}}}))
        self.assertEqual(len(py["packages"]),1)
        self.assertEqual(len(py["unresolved"]),2)
        bom=sbom("owner/repo","a"*40,lock,py)
        self.assertEqual(len(bom["components"]),4)
        self.assertIn({"ref":"pkg:npm/a@1.0.0","dependsOn":["pkg:npm/b@2.0.0"]},bom["dependencies"])
        exact,_=extract({"manifests":{},"lockfile":lock,"python_lockfile":py})
        self.assertIn(("PyPI","django","4.2.1"),exact)

    def test_cargo_inventory_and_advisory_scope(self):
        from forge_lockfiles import parse_cargo,sbom
        from forge_vulnerabilities import extract,make_report
        source='version = 4\n[[package]]\nname = "serde"\nversion = "1.0.219"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\n[[package]]\nname = "workspace"\nversion = "0.1.0"\n'
        lock=parse_cargo(source)
        self.assertEqual(len(lock["packages"]),1)
        self.assertEqual(len(lock["unresolved"]),1)
        self.assertEqual(sbom("owner/repo","a"*40,cargo_lock=lock)["components"][0]["purl"],"pkg:cargo/serde@1.0.219")
        inventory={"manifests":{},"cargo_lockfile":lock}
        exact,unresolved=extract(inventory)
        self.assertEqual(exact,[("crates.io","serde","1.0.219")])
        self.assertEqual(make_report(inventory,[],unresolved)["cargo_lockfile_sha256"],lock["sha256"])
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        rid=s.register(t,"owner/repo","research","a"*40,"MIT")
        inv=Inventory(s)
        def reader(path):
            if "/Cargo.lock?" in path:
                return blob(source,"Cargo.lock")
            raise HTTPError(path,404,"missing",{},None)
        inv.scan(t,rid,"a"*40,reader)
        inv.lockfile(t,rid,"a"*40,reader,kind="cargo")
        inv.scan(t,rid,"a"*40,reader)
        self.assertEqual(inv.sbom(t,rid,"a"*40)["components"][0]["purl"],"pkg:cargo/serde@1.0.219")
        def osv(queries):
            self.assertEqual(queries,[{"package":{"ecosystem":"crates.io","name":"serde"},"version":"1.0.219"}])
            return {"results":[{}]}
        result=Vulnerabilities(s).scan(t,rid,"a"*40,osv)
        self.assertEqual(result["queried"],1)
        self.assertEqual(result["coverage"],"partial")

    def test_cargo_exact_edges_without_guessing(self):
        from forge_lockfiles import parse_cargo,sbom
        source='''version = 4
[[package]]
name = "alpha"
version = "1.0.0"
source = "registry+https://github.com/rust-lang/crates.io-index"
dependencies = ["beta 2.0.0", "beta", "private", "absent"]
[[package]]
name = "beta"
version = "1.0.0"
source = "registry+https://github.com/rust-lang/crates.io-index"
[[package]]
name = "beta"
version = "2.0.0"
source = "registry+https://github.com/rust-lang/crates.io-index"
[[package]]
name = "private"
version = "1.0.0"
source = "git+https://example.invalid/repo"
'''
        lock=parse_cargo(source)
        self.assertEqual(lock["edges"],[{"from":"alpha@1.0.0","to":"beta@2.0.0","group":"locked"}])
        self.assertEqual(len(lock["unresolved_edges"]),3)
        self.assertEqual(sbom("owner/repo","a"*40,cargo_lock=lock)["dependencies"],[{"ref":"pkg:cargo/alpha@1.0.0","dependsOn":["pkg:cargo/beta@2.0.0"]}])

    def test_ambiguous_lockfiles_and_bounded_missing_edges(self):
        from forge_lockfiles import parse_pipfile,parse_cargo
        from unittest.mock import patch
        for parser,source in ((parse_npm,'{"lockfileVersion":3,"packages":{},"packages":{}}'),(parse_pipfile,'{"_meta":{"pipfile-spec":6,"sources":[]},"default":{},"default":{}}')):
            with self.assertRaisesRegex(ValueError,"Duplicate"):
                parser(source)
        malformed=parse_npm(json.dumps({"lockfileVersion":3,"packages":{"node_modules/../node_modules/a":{"version":"1.0.0"}}}))
        self.assertFalse(malformed["packages"])
        with self.assertRaises(ValueError):
            parse_npm('{"lockfileVersion":3,"packages":{"":[]}}')
        source={"_meta":{"pipfile-spec":6,"sources":[{"name":"pypi","url":"https://pypi.org/simple","verify_ssl":True},{"name":"pypi","url":"https://private.invalid/simple"}]},"default":{}}
        with self.assertRaisesRegex(ValueError,"duplicate"):
            parse_pipfile(json.dumps(source))
        npm=json.dumps({"lockfileVersion":3,"packages":{"":{"dependencies":{"a":"1","b":"1","c":"1"}}}})
        cargo='version = 4\n[[package]]\nname = "alpha"\nversion = "1.0.0"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\ndependencies = ["a","b","c"]\n'
        with patch("forge_lockfiles.MAX_GRAPH_EDGES",2):
            for parser,source in ((parse_npm,npm),(parse_cargo,cargo)):
                with self.assertRaisesRegex(ValueError,"edge limit"):
                    parser(source)

    def test_canonical_python_names_and_exact_lockfile_versions(self):
        from forge_lockfiles import parse_pipfile,parse_cargo
        with self.assertRaises(ValueError):
            parse_npm('{"lockfileVersion":3.0,"packages":{}}')
        with self.assertRaises(ValueError):
            parse_cargo('version = 4.0\npackage = []')
        meta={"pipfile-spec":6,"sources":[{"name":"pypi","url":"https://pypi.org/simple","verify_ssl":True}]}
        with self.assertRaisesRegex(ValueError,"canonical"):
            parse_pipfile(json.dumps({"_meta":meta,"default":{"My_Package":{"version":"==1.0"},"my-package":{"version":"==2.0"}}}))
        with self.assertRaises(ValueError):
            parse_pipfile(json.dumps({"_meta":dict(meta,**{"pipfile-spec":6.0})}))

    def test_concurrent_lockfile_merge_and_manifest_validation(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        token=s.auth.login("admin","long-password-1")
        sha="a"*40
        rid=s.register(token,"owner/repo","ui",sha,"MIT")
        inv=Inventory(s)
        def manifest(path):
            if "package.json" in path:
                return blob('{"dependencies":{"a":"1.2.3"}}',"package.json")
            raise HTTPError(path,404,"missing",{},None)
        inv.scan(token,rid,sha,manifest)
        def python_reader(path):
            return blob(json.dumps({"_meta":{"pipfile-spec":6,"sources":[{"name":"pypi","url":"https://pypi.org/simple","verify_ssl":True}]},"default":{"demo":{"version":"==1.0"}}}),"Pipfile.lock")
        def interleaved(path):
            inv.lockfile(token,rid,sha,python_reader,kind="pipfile")
            return blob('{"lockfileVersion":3,"packages":{"node_modules/a":{"version":"1.2.3"}}}',"package-lock.json")
        inv.lockfile(token,rid,sha,interleaved)
        latest=inv.get(token,rid,sha)["result"]
        self.assertIn("python_lockfile",latest)
        self.assertIn("lockfile",latest)
        self.assertEqual(len(inv.sbom(token,rid,sha)["components"]),2)
        for invalid in ('[]','{"dependencies":{},"dependencies":{}}'):
            with self.assertRaises(ValueError):
                inv.scan(token,rid,sha,lambda path:blob(invalid,"package.json"))
        self.assertEqual(inv.get(token,rid,sha)["result"],latest)

    def test_exact_registry_identities(self):
        from forge_lockfiles import valid_semver,valid_npm_name
        from forge_vulnerabilities import extract
        for version in ("1.2.3","0.0.0","1.2.3-alpha.1+001"):
            self.assertTrue(valid_semver(version))
        for version in ("01.2.3","1.02.3","1.2.3-alpha..1","1.2.3-01","1.2.3+","1.2.3+."):
            self.assertFalse(valid_semver(version))
        for name in ("@scope/..","@./item","..","."):
            self.assertFalse(valid_npm_name(name))
        source={"lockfileVersion":3,"packages":{"node_modules/@scope/..":{"version":"1.2.3"},"node_modules/bad":{"version":"01.2.3"},"node_modules/good":{"version":"1.2.3-alpha.1+001"}}}
        lock=parse_npm(json.dumps(source))
        self.assertEqual([p["name"] for p in lock["packages"]],["good"])
        self.assertEqual(len(lock["unresolved"]),2)
        exact,unresolved=extract({"manifests":{"package.json":{"status":"read","declared":{"dependencies":{"bad":"01.2.3","@scope/..":"1.2.3","good":"1.2.3"}}}}})
        self.assertEqual(exact,[("npm","good","1.2.3")])
        self.assertEqual(len(unresolved),2)

    def test_nuget_target_inventory_and_unverified_feed_scope(self):
        from forge_lockfiles import parse_nuget,sbom
        from forge_vulnerabilities import extract,make_report
        doc={"version":2,"dependencies":{"net8.0":{"Example":{"type":"Direct","resolved":"1.2.3","dependencies":{"Other":"2.0.0","Local":"1.0.0"}},"Other":{"type":"Transitive","resolved":"2.0.0"},"Local":{"type":"Project"}},"net9.0":{"Other":{"type":"CentralTransitive","resolved":"3.0.0"}}}}
        source=json.dumps(doc)
        lock=parse_nuget(source)
        self.assertEqual(len(lock["packages"]),3)
        self.assertEqual(lock["edges"],[{"from":"net8.0/example","to":"net8.0/other","group":"locked-target"}])
        self.assertEqual(len(lock["unresolved"]),1)
        self.assertEqual(len(lock["unresolved_edges"]),1)
        bom=sbom("owner/repo","a"*40,nuget_lock=lock)
        self.assertEqual(len(bom["components"]),3)
        self.assertIn({"ref":"pkg:nuget/example@1.2.3","dependsOn":["pkg:nuget/other@2.0.0"]},bom["dependencies"])
        self.assertEqual(bom["components"][0]["properties"][0]["value"],"declared-only; feed unverified")
        inventory={"manifests":{},"nuget_lockfile":lock}
        exact,unresolved=extract(inventory)
        self.assertEqual(exact,[])
        report=make_report(inventory,[],unresolved)
        self.assertEqual(report["coverage"],"partial")
        self.assertEqual(report["nuget_lockfile_sha256"],lock["sha256"])
        with self.assertRaises(ValueError):
            parse_nuget('{"version":1,"dependencies":{"net8.0":{"A":{},"a":{}}}}')
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        token=s.auth.login("admin","long-password-1")
        rid=s.register(token,"owner/repo","research","a"*40,"MIT")
        inv=Inventory(s)
        def reader(path):
            if "/packages.lock.json?" in path:
                return blob(source,"packages.lock.json")
            raise HTTPError(path,404,"missing",{},None)
        inv.scan(token,rid,"a"*40,reader)
        self.assertEqual(inv.lockfile(token,rid,"a"*40,reader,kind="nuget"),lock)
        inv.scan(token,rid,"a"*40,reader)
        self.assertEqual(inv.sbom(token,rid,"a"*40)["components"],bom["components"])

    def test_go_manifest_inventory_and_partial_advisory_scope(self):
        from forge_lockfiles import parse_gomod
        from forge_vulnerabilities import extract,make_report
        source="module github.com/example/project\n\ngo 1.23\nrequire (\n github.com/example/lib v1.2.3\n golang.org/x/text v0.3.0 // indirect\n)\n"
        manifest=parse_gomod(source)
        self.assertEqual(len(manifest["packages"]),2)
        self.assertTrue(manifest["packages"][1]["indirect"])
        for directive in ("replace github.com/example/lib => ../local","exclude github.com/example/lib v1.2.3","tool github.com/example/tool","unknown example"):
            modified=parse_gomod(source+directive+"\n")
            self.assertFalse(modified["packages"])
            self.assertEqual(len(modified["unresolved"]),2)
        for malformed in ("require (\n","require github.com/example/lib v2.0.0\n","require ../local v1.0.0\n"):
            with self.assertRaises(ValueError):
                parse_gomod(source+malformed)
        exact,unresolved=extract({"manifests":{},"go_manifest":manifest})
        self.assertEqual(exact,[("Go","github.com/example/lib","v1.2.3"),("Go","golang.org/x/text","v0.3.0")])
        self.assertEqual(make_report({"go_manifest":manifest},[],unresolved)["go_manifest_sha256"],manifest["sha256"])
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("admin","long-password-1","admin")
        t=s.auth.login("admin","long-password-1")
        rid=s.register(t,"owner/repo","research","a"*40,"MIT")
        inventory=Inventory(s)
        def reader(path):
            if "/go.mod?" in path:
                return blob(source,"go.mod")
            raise HTTPError(path,404,"missing",{},None)
        inventory.scan(t,rid,"a"*40,reader)
        self.assertEqual(inventory.go_manifest(t,rid,"a"*40,reader),manifest)
        inventory.scan(t,rid,"a"*40,reader)
        self.assertEqual(inventory.get(t,rid,"a"*40)["result"]["go_manifest"],manifest)
        def osv(queries):
            self.assertEqual(len(queries),2)
            self.assertEqual(queries[0]["package"]["ecosystem"],"Go")
            return {"results":[{"vulns":[{"id":"GO-FIXTURE"}]},{}]}
        report=Vulnerabilities(s).scan(t,rid,"a"*40,osv)
        self.assertEqual(report["coverage"],"partial")
        self.assertEqual(report["matches"],1)
        with self.assertRaises(ValueError):
            inventory.sbom(t,rid,"a"*40)
