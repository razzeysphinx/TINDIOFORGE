import json,unittest
from forge_generate import generate
from forge_assembly import assemble
from forge_registry import Registry
from forge_service import ForgeService
from forge_media import Media
from test_forge_media import image_fixture
class CanvasTests(unittest.TestCase):
    def test_order_and_width_validation(self):
        plan=[{"key":"section:information","span":"half"},{"key":"section:catalog","span":"half"},{"key":"section:request","span":"full"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        self.assertLess(files["index.html"].index("section:information"),files["index.html"].index("section:catalog"))
        for invalid in (plan[:-1],plan+[plan[0]],[dict(p,span="third") for p in plan]):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=invalid)
    def test_external_media_in_layout_and_no_raw_html(self):
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        s.auth.create_account("owner","long-password-1")
        t=s.auth.login("owner","long-password-1")
        i=Media(s).upload(t,"Photo","Red pixel",image_fixture(),True)["id"]
        brief=dict(name="Cafe",industry="restaurant",description="",items=["Coffee"],media={"mode":"image-reveal","title":"Image","asset_ids":[i]},canvas=[{"key":"media","span":"half"},{"key":"section:catalog","span":"half"},{"key":"section:information","span":"full"},{"key":"section:request","span":"full"}])
        files=assemble(s,t,brief)
        self.assertLess(files["index.html"].index('data-forge-block="media"'),files["index.html"].index('data-forge-block="section:catalog"'))
        with self.assertRaises(TypeError):
            assemble(s,t,dict(brief,external_blocks={"evil":"<script>alert(1)</script>"}))

    def test_nested_group_and_breakpoint_options(self):
        plan=[{"key":"section:catalog","span":"quarter","tablet":"half","mobile":"half","padding":"medium","surface":"panel","group":"start"},{"key":"section:information","span":"half","group":"continue"},{"key":"section:request","span":"full"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertIn('class="forge-canvas-group"',files["index.html"])
        self.assertIn("forge-tablet-half forge-mobile-half forge-pad-medium forge-surface-panel",files["index.html"])
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        for change in ({"padding":"<script>"},{"group":"continue"},{"mobile":"quarter"}):
            bad=[dict(plan[0],**change),*plan[1:]]
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=bad)

    def test_two_level_groups_and_parent_width(self):
        plan=[{"key":"section:catalog","span":"half","group":"start","group_span":"half","subgroup":"start","subgroup_span":"half"},{"key":"section:information","span":"full","group":"continue","subgroup":"continue"},{"key":"section:request","span":"full"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertIn('forge-canvas-group forge-group-span-half',files["index.html"])
        self.assertIn('forge-canvas-group forge-canvas-subgroup forge-group-span-half',files["index.html"])
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        for bad in ([dict(plan[0],subgroup="continue"),*plan[1:]],[dict(plan[0],group="none"),*plan[1:]],[*plan[:2],dict(plan[2],group="continue")]):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=bad)

    def test_explicit_columns_are_bounded_per_breakpoint(self):
        plan=[{"key":"section:catalog","span":"quarter","tablet":"half","mobile":"half","column":"10","tablet_column":"7","mobile_column":"7"},{"key":"section:information","span":"full"},{"key":"section:request","span":"full","column":"1"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        self.assertIn("forge-column-10 forge-tablet-column-7 forge-mobile-column-7",files["index.html"])
        self.assertIn("grid-column:10/span var(--forge-columns)",files["style.css"])
        for patch in ({"column":"11"},{"tablet_column":"8"},{"mobile_column":"8"},{"column":"0"},{"column":"1; color:red"},{"column":1}):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=[dict(plan[0],**patch),*plan[1:]])
        with self.assertRaises(ValueError):
            generate("Store","retail","",["Item"],canvas=[*plan[:2],dict(plan[2],column="2")])

    def test_deep_groups_and_invalid_continuations(self):
        from forge_canvas import arrange,MAX_EXTRA_DEPTH
        from html.parser import HTMLParser
        class Depth(HTMLParser):
            def __init__(self):
                super().__init__()
                self.depth=0
                self.blocks={}
            def handle_starttag(self,tag,attrs):
                if tag=="div":
                    self.depth+=1
                    block=dict(attrs).get("data-forge-block")
                    if block:
                        self.blocks[block]=self.depth
            def handle_endtag(self,tag):
                if tag=="div":
                    self.depth-=1
        plan=[{"key":"section:catalog","span":"half","group":"start","subgroup":"start","nested":["start:full"]*MAX_EXTRA_DEPTH},{"key":"section:information","span":"half","group":"continue","subgroup":"continue","nested":["continue"]*MAX_EXTRA_DEPTH},{"key":"section:request","span":"full"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        html,_,_=arrange({p["key"]:"<section>content</section>" for p in plan},plan)
        parser=Depth()
        parser.feed(html)
        self.assertEqual(parser.blocks,{"section:catalog":9,"section:information":9,"section:request":1})
        self.assertEqual(parser.depth,0)
        for first,second in (
            (dict(plan[0],nested=["continue"]),plan[1]),
            (dict(plan[0],nested=["start:full"]*(MAX_EXTRA_DEPTH+1)),plan[1]),
            (dict(plan[0],nested=["start:full"],subgroup="none"),plan[1]),
            (plan[0],dict(plan[1],nested=["start:full","continue"])),
            (dict(plan[0],nested=[{"html":"evil"}]),plan[1]),
        ):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=[first,second,plan[2]])
        with self.assertRaises(ValueError):
            generate("Store","retail","",["Item"],canvas=[dict(plan[0],nested=["start:half"]),dict(plan[1],nested=["continue"]),dict(plan[2],group="continue",subgroup="continue",nested=["continue"])])
        secondary=[{"slug":"team","title":"Team","body":"Actual team","canvas":[{"key":"body","span":"full","group":"start","subgroup":"start","nested":["start:full"]*3}]}]
        self.assertIn("forge-canvas-deep-group",generate("Store","retail","",["Item"],pages=secondary)["team.html"])

    def test_responsive_flow_offsets(self):
        plan=[{"key":"section:catalog","span":"half","column":"3","offset":"large","tablet_offset":"small","mobile_offset":"none"},{"key":"section:information","span":"full"},{"key":"section:request","span":"full"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        self.assertIn("forge-offset-large forge-tablet-offset-small forge-mobile-offset-none",files["index.html"])
        self.assertIn(".forge-canvas-item.forge-offset-large{margin-block-start:2rem}",files["style.css"])
        for bad in ("-1px","10000px","url(evil)",True,3):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=[dict(plan[0],offset=bad),*plan[1:]])
        page={"slug":"team","title":"Team","body":"Real content","canvas":[{"key":"body","span":"full","mobile_offset":"extra"}]}
        self.assertIn("forge-mobile-offset-extra",generate("Store","retail","",["Item"],pages=[page])["team.html"])

    def test_responsive_block_style_controls(self):
        plan=[{"key":"section:catalog","span":"half","padding":"medium","tablet_padding":"small","mobile_padding":"none","min_height":"large","tablet_height":"medium","mobile_height":"auto","self_align":"stretch","surface":"accent-line"},{"key":"section:information","span":"half","surface":"outlined"},{"key":"section:request","span":"full"}]
        files=generate("Store","retail","",["Item"],canvas=plan)
        self.assertEqual(json.loads(files["LAYOUT.json"]),plan)
        for marker in ("forge-tablet-pad-small","forge-mobile-pad-none","forge-height-large","forge-tablet-height-medium","forge-mobile-height-auto","forge-self-stretch","forge-surface-accent-line","forge-surface-outlined"):
            self.assertIn(marker,files["index.html"])
        self.assertIn(".forge-canvas-item.forge-mobile-height-auto{min-height:0}",files["style.css"])
        for patch in ({"tablet_padding":"url(evil)"},{"mobile_height":"100vh"},{"min_height":10},{"surface":"background:red"},{"self_align":"unsafe end"}):
            with self.assertRaises(ValueError):
                generate("Store","retail","",["Item"],canvas=[dict(plan[0],**patch),*plan[1:]])
        page={"slug":"team","title":"Team","body":"Real content","canvas":[{"key":"body","span":"full","min_height":"small","surface":"outlined"}]}
        self.assertIn("forge-height-small",generate("Store","retail","",["Item"],pages=[page])["team.html"])

    def test_named_block_style_isolation_and_validation(self):
        from forge_canvas import BlockStyles
        from forge_registry import Registry
        from forge_service import ForgeService
        r=Registry(":memory:")
        self.addCleanup(r.close)
        s=ForgeService(r)
        for name in ("owner","other"):
            s.auth.create_account(name,"long-password-123")
        a=s.auth.login("owner","long-password-123")
        b=s.auth.login("other","long-password-123")
        styles=BlockStyles(s)
        style={"surface":"outlined","mobile_padding":"small","min_height":"medium"}
        saved=styles.save(a,"Cards",style)
        self.assertEqual(styles.list(b),[])
        copy=styles.list(a)[0]["style"]
        self.assertEqual(copy,style)
        for invalid in ({"span":"half"},{"key":"body"},{"group":"start"},{"padding":"url(evil)"},{"surface":True}):
            with self.assertRaises(ValueError):
                styles.save(a,"Invalid",invalid)
        with self.assertRaises(ValueError):
            styles.save(b,"Other",style,saved["id"],1)
        with self.assertRaises(ValueError):
            styles.remove(b,saved["id"],1)
        self.assertEqual(styles.save(a,"Cards",{"surface":"plain"},saved["id"],1)["revision"],2)
        with self.assertRaises(ValueError):
            styles.remove(a,saved["id"],1)
        styles.remove(a,saved["id"],2)
        self.assertEqual(styles.list(a),[])
        plan=[dict(key="section:catalog",span="half",**copy),dict(key="section:information",span="full"),dict(key="section:request",span="full")]
        self.assertIn("forge-surface-outlined",generate("Store","retail","",["Item"],canvas=plan)["index.html"])
