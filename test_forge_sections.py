import unittest
from forge_generate import generate
class SectionTests(unittest.TestCase):
    def test_order_and_visibility(self):
        for industry in ("restaurant","clinic","retail"):
            brief=dict(name="Business",industry=industry,description="",items=["Item"])
            result=generate(**brief,sections=["request","catalog"])
            self.assertLess(result["index.html"].index("Send a request"),result["index.html"].index("<ul>"))
            self.assertNotIn("Contact the business directly",result["index.html"])
            blank=generate(**brief,sections=[])
            self.assertIn("<main></main>",blank["index.html"])
            self.assertNotIn("Send a request",blank["index.html"])
            for invalid in (["catalog","catalog"],["script"],"catalog"):
                with self.assertRaises(ValueError):
                    generate(**brief,sections=invalid)
