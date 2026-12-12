"""Regression coverage for the bounded generated-source quality gate."""
import unittest
from forge_quality import audit
from forge_generate import generate


class QualityGateTests(unittest.TestCase):
    def inspect(self,body):
        files={"index.html":'<!doctype html><html lang="en"><head><title>Fixture</title></head><body><main><h1>Fixture</h1>'+body+'</main></body></html>',"style.css":":focus-visible{outline:2px solid}"}
        return {row["id"]:row["status"] for row in audit(files)["checks"]}

    def test_request_method_and_override(self):
        base='<form action="/estimate" method="post"><label>Quantity <input name="quantity"></label><button>Calculate</button></form>'
        checks=self.inspect(base)
        self.assertEqual(checks["request-post-method"],"pass")
        self.assertEqual(checks["no-form-overrides"],"pass")
        for method in ('method="get"','method=""',''):
            self.assertEqual(self.inspect(base.replace('method="post"',method))["request-post-method"],"fail")
        for override in ('formaction="/estimate"','formmethod="get"','formtarget="_blank"','formnovalidate','formenctype="text/plain"'):
            self.assertEqual(self.inspect(base.replace("<button>","<button "+override+">"))["no-form-overrides"],"fail")

    def test_fragment_target_check(self):
        self.assertEqual(self.inspect('<a href="#details">Details</a><section id="details">Details</section>')["local-fragment-targets"],"pass")
        self.assertEqual(self.inspect('<a href="#missing">Details</a>')["local-fragment-targets"],"fail")
        self.assertEqual(self.inspect('<a href="#">Top</a>')["local-fragment-targets"],"pass")

    def test_generated_business_forms(self):
        for industry in ("restaurant","clinic","retail"):
            files=generate("Fixture",industry,"",["Example"])
            result=audit(files)
            self.assertEqual(result["passed"],result["total"],(industry,result))
