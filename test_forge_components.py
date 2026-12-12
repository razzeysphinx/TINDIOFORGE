import unittest,json
from forge_components import catalog,preview
from forge_generate import generate

class ComponentTests(unittest.TestCase):
    def test_configurable_components(self):
        blocks=[]
        for item in catalog():
            block=dict(component=item["id"],title="<script>",rows=[{"label":"Label","value":"<img>"}])
            blocks.append(block)
            result=preview(block)
            self.assertIn("&lt;script&gt;",result["html"])
            self.assertNotIn("<img>",result["html"])
        self.assertEqual(len(blocks),120)
        for start in range(0,len(blocks),4):
            result=generate("Business","retail","",["Product"],component_blocks=blocks[start:start+4])
            self.assertEqual(len(json.loads(result["COMPONENTS.json"])),4)
            self.assertEqual(result["index.html"].count('class="forge-component '),4)
            qa=json.loads(result["QUALITY.json"])
            self.assertEqual(qa["passed"],qa["total"])
        with self.assertRaises(ValueError):
            generate("Business","retail","",["Product"],component_blocks=blocks*2)
        with self.assertRaises(ValueError):
            preview({"component":"unknown","title":"x","rows":[]})

    def test_twelve_component_capacity_and_section_layout(self):
        from forge_components import normalize_section,MAX_COMPONENTS
        blocks=[dict(component="feature-grid",title="Actual "+str(i),rows=[dict(label="Feature",value="Details")]) for i in range(MAX_COMPONENTS)]
        canvas=[dict(key="component:"+str(i),span="half") for i in reversed(range(MAX_COMPONENTS))]
        self.assertEqual(normalize_section(dict(blocks=blocks,canvas=canvas))["canvas"],canvas)
        result=generate("Business","retail","",["Product"],sections=[],component_blocks=blocks,canvas=canvas,pages=[dict(slug="details",title="Details",body="Actual facts",component_blocks=blocks,canvas=[dict(key="body",span="full"),*canvas])])
        self.assertEqual(len(json.loads(result["COMPONENTS.json"])),12)
        self.assertEqual(result["index.html"].count('class="forge-component '),12)
        self.assertEqual(result["details.html"].count('class="forge-component '),12)
        self.assertLess(result["index.html"].index("Actual 11"),result["index.html"].index("Actual 0"))
        with self.assertRaises(ValueError):
            generate("Business","retail","",["Product"],component_blocks=blocks+[blocks[0]])
        with self.assertRaises(ValueError):
            normalize_section(dict(blocks=blocks+[blocks[0]],canvas=canvas))

    def test_new_semantic_patterns(self):
        for component,marker in (("preparation-checklist",'<ul class="forge-checklist">'),("safety-notices",'<div class="forge-callout">')):
            html=preview(dict(component=component,title="Guide",rows=[dict(label="<unsafe>",value="Actual instructions")]))["html"]
            self.assertIn(marker,html)
            self.assertIn("&lt;unsafe&gt;",html)
            self.assertNotIn("<unsafe>",html)
            self.assertNotIn("<input",html)

    def test_expanded_templates(self):
        from forge_templates import catalog
        self.assertEqual(len(catalog()),60)
        for row in catalog():
            result=generate("Business","retail","",["Product"],layout=row["id"])
            self.assertIn("Product",result["index.html"])
            qa=json.loads(result["QUALITY.json"])
            self.assertEqual(qa["passed"],qa["total"])

    def test_private_component_presets_are_independent_snapshots(self):
        from forge_registry import Registry
        from forge_service import ForgeService
        from forge_components import ComponentPresets
        from forge_projects import Projects
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for username in ("owner","other"):
            s.auth.create_account(username,"long-password-123")
        a=s.auth.login("owner","long-password-123")
        b=s.auth.login("other","long-password-123")
        presets=ComponentPresets(s)
        block={"component":"feature-grid","title":"Original","rows":[{"label":"Actual","value":"Detail"}]}
        saved=presets.save(a,"Reusable",block)
        self.assertEqual(presets.list(b),[])
        copied=presets.list(a)[0]["block"]
        projects=Projects(s)
        projects.save(a,dict(name="Shop",industry="retail",description="",items=["Item"],component_blocks=[copied]))
        for actor in (b,a):
            revision=1 if actor==b else 0
            with self.assertRaises(ValueError):
                presets.save(actor,"Changed",block,saved["id"],revision)
        with self.assertRaises(ValueError):
            presets.remove(b,saved["id"],1)
        changed=dict(block,title="Updated")
        self.assertEqual(presets.save(a,"Reusable",changed,saved["id"],1)["revision"],2)
        with self.assertRaises(ValueError):
            presets.remove(a,saved["id"],1)
        presets.remove(a,saved["id"],2)
        self.assertEqual(presets.list(a),[])
        self.assertEqual(projects.list(a)[0]["brief"]["component_blocks"],[block])

    def test_private_multi_block_section_snapshots(self):
        from forge_registry import Registry
        from forge_service import ForgeService
        from forge_components import SectionPresets
        from forge_projects import Projects
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for username in ("owner","other"):
            s.auth.create_account(username,"long-password-123")
        a=s.auth.login("owner","long-password-123")
        b=s.auth.login("other","long-password-123")
        presets=SectionPresets(s)
        block={"component":"feature-grid","title":"Original","rows":[{"label":"Actual","value":"Detail"}]}
        snapshot={"blocks":[block,dict(block,title="Second")],"canvas":[{"key":"component:1","span":"half","group":"start","subgroup":"start","nested":["start:full"]},{"key":"component:0","span":"half","group":"continue","subgroup":"continue","nested":["continue"]}]}
        saved=presets.save(a,"Reusable section",snapshot)
        self.assertEqual(presets.list(b),[])
        copied=presets.list(a)[0]["section"]
        self.assertEqual(copied,snapshot)
        for actor,revision in ((b,1),(a,0)):
            with self.assertRaises(ValueError):
                presets.save(actor,"Changed",snapshot,saved["id"],revision)
        with self.assertRaises(ValueError):
            presets.remove(b,saved["id"],1)
        for bad in (dict(snapshot,canvas=None),dict(snapshot,blocks=[block]),dict(snapshot,canvas=[dict(snapshot["canvas"][0],key="section:request"),snapshot["canvas"][1]]),dict(snapshot,canvas=[dict(snapshot["canvas"][0],offset="url(evil)"),snapshot["canvas"][1]]),dict(snapshot,secret="x")):
            with self.assertRaises(ValueError):
                presets.save(a,"Bad",bad)
        brief=dict(name="Shop",industry="retail",description="",items=["Item"],component_blocks=copied["blocks"],canvas=[{"key":"section:"+k,"span":"full"} for k in ("catalog","information","request")]+copied["canvas"])
        projects=Projects(s)
        projects.save(a,brief)
        html=generate(**brief)["index.html"]
        self.assertLess(html.index('data-forge-block="component:1"'),html.index('data-forge-block="component:0"'))
        changed=dict(snapshot,blocks=[dict(block,title="Changed"),snapshot["blocks"][1]])
        self.assertEqual(presets.save(a,"Reusable section",changed,saved["id"],1)["revision"],2)
        presets.remove(a,saved["id"],2)
        self.assertEqual(presets.list(a),[])
        self.assertEqual(projects.list(a)[0]["brief"],brief)

    def test_section_preview_uses_validated_layout_and_escaped_content(self):
        from forge_components import section_preview
        block=dict(component="feature-grid",title="<script>unsafe</script>",rows=[dict(label="Actual",value="Real details")])
        snapshot=dict(blocks=[block,dict(block,title="Second")],canvas=[dict(key="component:1",span="half",group="start"),dict(key="component:0",span="half",group="continue",mobile="half")])
        result=section_preview(snapshot)
        self.assertEqual(result["config"],snapshot)
        html=result["html"]
        self.assertIn('main class="forge-canvas"',html)
        self.assertIn("forge-mobile-half",html)
        self.assertIn("forge-canvas-group",html)
        self.assertIn("&lt;script&gt;unsafe&lt;/script&gt;",html)
        self.assertNotIn("<script>",html)
        self.assertLess(html.index('data-forge-block="component:1"'),html.index('data-forge-block="component:0"'))
        themed=section_preview(snapshot,{"accent":"#123456","design":{"palette":"warm","density":"spacious","heading_font":"editorial"}})
        self.assertEqual(themed["config"],snapshot)
        self.assertIn("--forge-accent:#123456;",themed["html"])
        self.assertIn("--forge-background:#faf5eb;",themed["html"])
        self.assertIn("--forge-spacing:1.5rem;",themed["html"])
        self.assertIn("font-family:var(--forge-heading_font)",themed["html"])
        for theme in ({"accent":"red;url(evil)","design":{}},{"accent":"#123456","design":{"font":"url(evil)"}},{"accent":"#123456","design":{},"css":"bad"}):
            with self.assertRaises(ValueError):
                section_preview(snapshot,theme)
        with self.assertRaises(ValueError):
            section_preview(dict(snapshot,canvas=[dict(key="component:0",span="full"),dict(key="component:0",span="full")]))

    def test_additional_semantic_renderers(self):
        for component,marker in (("glossary-cards",'<dl class="forge-definition-cards">'),("release-history",'<ol class="forge-timeline">'),("decision-guide",'<dl class="forge-split-list">')):
            block=dict(component=component,title="Reference",rows=[dict(label="<script>",value="Actual detail")])
            html=preview(block)["html"]
            self.assertIn(marker,html)
            self.assertIn("&lt;script&gt;",html)
            self.assertNotIn("<script>",html)

    def test_facts_and_note_patterns(self):
        for component,marker in (("service-facts",'<dl class="forge-fact-tiles">'),("service-notes",'<ul class="forge-note-stack">')):
            result=preview(dict(component=component,title="Actual information",rows=[dict(label="<unsafe>",value="Real detail")]))
            self.assertIn(marker,result["html"])
            self.assertIn("&lt;unsafe&gt;",result["html"])
            self.assertNotIn("<unsafe>",result["html"])

    def test_index_pair_and_disclosure_patterns(self):
        patterns={"service-index":("index-list",'<ol class="forge-index-list">'),"product-highlights":("feature-pairs",'<div class="forge-feature-pairs">'),"warranty-questions":("compact-disclosure",'<div class="forge-compact-disclosure">')}
        for component,(pattern,marker) in patterns.items():
            self.assertEqual(next(row["pattern"] for row in catalog() if row["id"]==component),pattern)
            html=preview(dict(component=component,title="Actual",rows=[dict(label="<unsafe>",value="Real detail")]))["html"]
            self.assertIn(marker,html)
            self.assertIn("&lt;unsafe&gt;",html)
            self.assertNotIn("<unsafe>",html)

    def test_milestone_patterns(self):
        for component,marker in (("feature-matrix",'<dl class="forge-matrix">'),("visit-overview",'<ol class="forge-section-rail">'),("key-takeaways",'<div class="forge-summary-cards">')):
            result=preview(dict(component=component,title="Real details",rows=[dict(label="<unsafe>",value="Actual content")]))
            self.assertIn(marker,result["html"])
            self.assertIn("&lt;unsafe&gt;",result["html"])
            self.assertNotIn("<unsafe>",result["html"])

    def test_editorial_option_stage_and_ledger_patterns(self):
        for component,marker in (("editorial-dossier",'<div class="forge-editorial-dossier">'),("service-options",'<ul class="forge-option-panels">'),("implementation-path",'<ol class="forge-stage-path">'),("service-disclosures",'<dl class="forge-reference-ledger">')):
            block=dict(component=component,title="Actual information",rows=[dict(label="<script>",value="Actual detail")])
            result=preview(block)["html"]
            self.assertIn(marker,result)
            self.assertIn("&lt;script&gt;",result)
            self.assertNotIn("<script>",result)
