import json,unittest
from forge_industries import profiles,validate_details
from forge_generate import generate
from forge_templates import TEMPLATES

class IndustryTests(unittest.TestCase):
    def test_every_profile_generates(self):
        self.assertGreaterEqual(len(profiles()),12)
        for p in profiles():
            for layout in TEMPLATES:
                with self.subTest(industry=p["id"],layout=layout):
                    files=generate("Business",p["id"],"",["Service"],layout=layout,sections=["catalog","information","request","faq","about"],content={"information":"Open on request","about":"Local team","faq":[{"question":"Hours?","answer":"Contact us"}]})
                    self.assertIn(p["catalog_label"],files["index.html"])
                    self.assertIn("Local team",files["index.html"])
                    self.assertIn("Hours?",files["index.html"])
                    for field in p["fields"]:
                        self.assertIn('name="'+field+'"',files["index.html"])
                    self.assertEqual(json.loads(files["project.json"])["layout"],layout)
                    self.assertIn("forge_industries.py",files)
                    report=json.loads(files["QUALITY.json"])
                    self.assertEqual(report["passed"],report["total"])
    def test_inquiry_validation(self):
        self.assertEqual(validate_details("professional",{"message":"  Quote please "}),{"message":"Quote please"})
        with self.assertRaises(ValueError):
            validate_details("agency",{"message":""})
        with self.assertRaises(ValueError):
            generate("Business","retail","",["Item"],content={"faq":[{"question":"Q","answer":""}]})
