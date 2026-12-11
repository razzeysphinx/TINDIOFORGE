import unittest
from html.parser import HTMLParser
from forge_generate import generate

class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
        self.attrs=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag)
        self.attrs.append((tag,dict(attrs)))

class AccessibilityStructureTests(unittest.TestCase):
    def test_semantic_structure(self):
        for industry in ("restaurant","clinic","retail"):
            p=Structure()
            p.feed(generate(name="Demo",industry=industry,description="Example",items=["Item"])["index.html"])
            self.assertEqual(p.tags.count("h1"),1)
            self.assertEqual(p.tags.count("main"),1)
            self.assertIn(("html",{"lang":"en"}),p.attrs)
            self.assertEqual(p.tags.count("label"),{"restaurant":5,"clinic":4,"retail":3}[industry])
            self.assertIn("button",p.tags)
