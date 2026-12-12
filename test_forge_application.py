import unittest,json,tempfile,subprocess,sys,time,socket
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from urllib.parse import urlencode
from forge_application import normalize,calculate
from forge_generate import generate

CONFIG={"version":1,"kind":"quantity-estimate","title":"Quote fixture","currency":"PHP","max_quantity":10,"rates":[{"item":"Coffee","price_minor":12500}],"addon":{"label":"Gift wrap","price_minor":2500}}

class ApplicationTests(unittest.TestCase):
    def test_validation_calculation_and_export(self):
        config=normalize(CONFIG,["Coffee"])
        self.assertEqual(calculate(config,{"item":"Coffee","quantity":"3","addon":"yes"})["total_minor"],40000)
        self.assertEqual(calculate(config,{"item":"Coffee","quantity":"3"})["total_minor"],37500)
        for bad in (dict(CONFIG,version=True),dict(CONFIG,max_quantity=101),dict(CONFIG,rates=[{"item":"Coffee","price_minor":True}]),dict(CONFIG,rates=[{"item":"Missing","price_minor":1}]),dict(CONFIG,script="bad")):
            with self.assertRaises(ValueError): normalize(bad,["Coffee"])
        for bad in ({"item":"Coffee","quantity":"11"},{"item":"Coffee","quantity":"01"},{"item":"Coffee","quantity":"1","price_minor":"1"},{"item":"Other","quantity":"1"},{"item":"Coffee","quantity":"1","addon":"no"}):
            with self.assertRaises(ValueError): calculate(config,bad)
        files=generate("Cafe","restaurant","",["Coffee"],application=CONFIG)
        self.assertIn('action="/estimate"',files["index.html"])
        self.assertIn('value="Coffee">Coffee — PHP 125.00 / unit',files["index.html"])
        self.assertIn('Add-on price: PHP 25.00 per estimate.',files["index.html"])
        self.assertEqual(json.loads(files["project.json"])["application"],config)
        report=json.loads(files["QUALITY.json"])
        self.assertEqual(report["passed"],report["total"])
        self.assertNotIn('action="/estimate"',generate("Cafe","restaurant","",["Coffee"])["index.html"])

    def test_private_scenario_suite_revisions_and_isolation(self):
        from forge_application import ScenarioSuites
        from forge_registry import Registry
        from forge_service import ForgeService
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("a","b"):
            s.auth.create_account(name,"long-password-123")
        a=s.auth.login("a","long-password-123")
        b=s.auth.login("b","long-password-123")
        suites=ScenarioSuites(s)
        cases=[dict(name="Actual price",values={"item":"Coffee","quantity":"1"},expected_total_minor=12500)]
        created=suites.save(a,"Coffee tests","PHP",cases)
        i=created["id"]
        self.assertEqual(suites.list(b),[])
        self.assertEqual(suites.read(a,i)["cases"],cases)
        with self.assertRaises(LookupError):
            suites.read(b,i)
        with self.assertRaises(ValueError):
            suites.save(b,"Other","PHP",cases,i,1)
        changed=suites.save(a,"Coffee tests","PHP",[dict(cases[0],expected_total_minor=12000)],i,1)
        self.assertEqual(changed["revision"],2)
        with self.assertRaises(ValueError):
            suites.remove(a,i,1)
        with self.assertRaises(ValueError):
            suites.remove(b,i,2)
        self.assertEqual(suites.remove(a,i,2),{"ok":True})
        self.assertEqual(suites.list(a),[])

    def test_authored_scenarios_compare_expected_totals_and_rejections(self):
        from forge_application import scenario_report
        config=normalize(CONFIG,["Coffee"])
        cases=[dict(name="Actual price",values={"item":"Coffee","quantity":"3","addon":"yes"},expected_total_minor=40000),
               dict(name="Incorrect expectation",values={"item":"Coffee","quantity":"3"},expected_total_minor=100),
               dict(name="Invalid quantity",values={"item":"Coffee","quantity":"11"},expected_total_minor=None),
               dict(name="Unexpected acceptance",values={"item":"Coffee","quantity":"1"},expected_total_minor=None)]
        report=scenario_report(config,cases)
        self.assertEqual(report["passed"],2)
        self.assertEqual([row["passed"] for row in report["cases"]],[True,False,True,False])
        self.assertEqual(report["cases"][1]["actual_total_minor"],37500)
        self.assertIsNone(report["cases"][2]["actual_total_minor"])
        for invalid in ([],cases*8,[dict(cases[0],expected_total_minor=True)],[cases[0],cases[0]],[dict(cases[0],values={"quantity":1})]):
            with self.assertRaises(ValueError):
                scenario_report(config,invalid)

    def test_boundary_examples_cover_tiers_and_eligibility(self):
        from forge_application import boundary_report
        config=normalize(dict(CONFIG,tiers=[{"item":"Coffee","minimum_quantity":5,"price_minor":9000}],addon=dict(CONFIG["addon"],minimum_quantity=3)),["Coffee"])
        report=boundary_report(config)
        self.assertEqual([row["quantity"] for row in report["cases"]],[1,2,3,4,5,10])
        rows={row["quantity"]:row for row in report["cases"]}
        self.assertEqual(rows[2]["eligible_addons"],[])
        self.assertEqual(rows[3]["eligible_addons"],["addon"])
        self.assertEqual(rows[3]["all_eligible_minor"],40000)
        self.assertEqual(rows[5]["unit_minor"],9000)
        self.assertEqual(rows[5]["base_minor"],45000)
        self.assertEqual(rows[5]["all_eligible_minor"],47500)
        self.assertEqual(report["currency"],"PHP")
        with self.assertRaises(ValueError):
            boundary_report(None)

    def test_conditional_addon_and_legacy_configuration(self):
        config=normalize(CONFIG,["Coffee"])
        self.assertEqual(config["addon"]["minimum_quantity"],1)
        self.assertEqual(config["addon"]["eligible_items"],["Coffee"])
        configured=dict(CONFIG,rates=[*CONFIG["rates"],{"item":"Tea","price_minor":9000}],addon=dict(CONFIG["addon"],minimum_quantity=2,eligible_items=["Coffee"]))
        checked=normalize(configured,["Coffee","Tea"])
        self.assertEqual(calculate(checked,{"item":"Coffee","quantity":"2","addon":"yes"})["total_minor"],27500)
        for values in ({"item":"Coffee","quantity":"1","addon":"yes"},{"item":"Tea","quantity":"2","addon":"yes"}):
            with self.assertRaises(ValueError): calculate(checked,values)
        for rule in (dict(CONFIG["addon"],minimum_quantity=11),dict(CONFIG["addon"],eligible_items=["Missing"]),dict(CONFIG["addon"],eligible_items=["Coffee","Coffee"])):
            with self.assertRaises(ValueError): normalize(dict(CONFIG,addon=rule),["Coffee"])
        from forge_framework import adapt
        for target in ("react-client","vue-client","next-client"):
            public=json.loads(adapt(generate("Cafe","restaurant","",["Coffee","Tea"],application=configured),target)["framework/public-project.json"])
            self.assertEqual(public["application"],checked)

    def test_per_unit_addon_billing(self):
        legacy=normalize(CONFIG,["Coffee"])
        self.assertEqual(legacy["addon"]["billing"],"fixed")
        configured=dict(CONFIG,addon=dict(CONFIG["addon"],billing="per-unit",minimum_quantity=2))
        checked=normalize(configured,["Coffee"])
        self.assertEqual(calculate(checked,{"item":"Coffee","quantity":"3","addon":"yes"})["total_minor"],45000)
        self.assertEqual(calculate(checked,{"item":"Coffee","quantity":"3"})["total_minor"],37500)
        with self.assertRaises(ValueError):
            calculate(checked,{"item":"Coffee","quantity":"1","addon":"yes"})
        for invalid in ("percentage",True,None,[]):
            with self.assertRaises(ValueError):
                normalize(dict(CONFIG,addon=dict(CONFIG["addon"],billing=invalid)),["Coffee"])
        files=generate("Cafe","restaurant","",["Coffee"],application=configured)
        self.assertIn("Add-on price: PHP 25.00 per unit.",files["index.html"])
        self.assertEqual(json.loads(files["project.json"])["application"],checked)

    def test_quantity_pricing_tiers(self):
        tiers=[{"item":"Coffee","minimum_quantity":5,"price_minor":9000},{"item":"Coffee","minimum_quantity":3,"price_minor":11000}]
        config=normalize(dict(CONFIG,tiers=tiers),["Coffee"])
        self.assertEqual([t["minimum_quantity"] for t in config["tiers"]],[3,5])
        for quantity,unit in ((1,12500),(2,12500),(3,11000),(4,11000),(5,9000),(10,9000)):
            result=calculate(config,{"item":"Coffee","quantity":str(quantity),"addon":"yes"})
            self.assertEqual(result["unit_minor"],unit)
            self.assertEqual(result["total_minor"],quantity*unit+2500)
        for bad in (None,{},[tiers[0],tiers[0]],[dict(tiers[0],item="Missing")],[dict(tiers[0],minimum_quantity=1)],[dict(tiers[0],minimum_quantity=11)],[dict(tiers[0],minimum_quantity=True)],[dict(tiers[0],price_minor=-1)],[dict(tiers[0],price_minor=True)],[dict(tiers[0],minimum_quantity=n) for n in range(2,8)]):
            with self.assertRaises(ValueError):
                normalize(dict(CONFIG,tiers=bad),["Coffee"])
        self.assertNotIn("tiers",normalize(CONFIG,["Coffee"]))
        files=generate("Cafe","restaurant","",["Coffee"],application=dict(CONFIG,tiers=tiers))
        self.assertIn("Coffee: 3+ units — PHP 110.00 / unit",files["index.html"])
        self.assertEqual(json.loads(files["project.json"])["application"],config)
        from forge_framework import adapt
        for target in ("react-client","vue-client","next-client"):
            self.assertEqual(json.loads(adapt(files,target)["framework/public-project.json"])["application"],config)

    def test_multiple_addons(self):
        extra={"id":"delivery","label":"Delivery","price_minor":5000,"minimum_quantity":2}
        other={"id":"pack","label":"Packaging","price_minor":1000,"billing":"per-unit"}
        configured=dict(CONFIG,extra_addons=[extra,other])
        config=normalize(configured,["Coffee"])
        self.assertEqual(normalize(config,["Coffee"]),config)
        result=calculate(config,{"item":"Coffee","quantity":"3","addon":"yes","addon-delivery":"yes","addon-pack":"yes"})
        self.assertEqual(result["total_minor"],48000)
        self.assertEqual([line["amount_minor"] for line in result["addon_lines"]],[2500,5000,3000])
        for values in ({"item":"Coffee","quantity":"1","addon-delivery":"yes"},{"item":"Coffee","quantity":"3","addon-unknown":"yes"},{"item":"Coffee","quantity":"3","addon-pack":"no"}):
            with self.assertRaises(ValueError):
                calculate(config,values)
        for extras in (None,[extra,extra],[dict(extra,id="BAD")],[dict(extra,price_minor=True)],[dict(extra,eligible_items=["Missing"])],[dict(extra,id="x"+str(i)) for i in range(4)]):
            with self.assertRaises(ValueError):
                normalize(dict(CONFIG,extra_addons=extras),["Coffee"])
        files=generate("Cafe","restaurant","",["Coffee"],application=configured)
        self.assertIn('name="addon-delivery"',files["index.html"])
        from forge_framework import adapt
        for target in ("react-client","vue-client","next-client"):
            self.assertEqual(json.loads(adapt(files,target)["framework/public-project.json"])["application"],config)

    def test_standalone_native_and_json_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,value in generate("Cafe","restaurant","",["Coffee"],application=CONFIG).items():
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(value,encoding="utf-8")
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
            server=subprocess.Popen([sys.executable,"server.py","--port",str(port)],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                base="http://127.0.0.1:"+str(port)
                for _ in range(100):
                    try:
                        with urlopen(base,timeout=1): break
                    except OSError: time.sleep(.05)
                data=urlencode({"item":"Coffee","quantity":"3","addon":"yes"}).encode()
                with urlopen(Request(base+"/estimate",data=data,headers={"Accept":"application/json"})) as response:
                    result=json.load(response)
                    self.assertEqual(result,dict(item="Coffee",quantity=3,unit_minor=12500,subtotal_minor=37500,addon_minor=2500,total_minor=40000,currency="PHP"))
                    self.assertEqual(response.headers["Cache-Control"],"no-store")
                with urlopen(Request(base+"/estimate",data=data)) as response:
                    html=response.read().decode()
                    for line in ("Unit price: PHP 125.00","Items subtotal: PHP 375.00","Add-on: PHP 25.00","Estimated total: PHP 400.00"):
                        self.assertIn(line,html)
                with self.assertRaises(HTTPError) as e:
                    urlopen(Request(base+"/estimate",data=data+b"&price_minor=1"))
                self.assertEqual(e.exception.code,400)
                self.assertFalse((root/"requests.db").exists())
            finally:
                server.terminate();server.wait(timeout=10)
