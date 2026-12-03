import unittest
from analysis.engine import *
from analysis.evidence import validate

class EngineTest(unittest.TestCase):
    def test_financial(self):
        self.assertAlmostEqual(cagr(100,121,2),.1)
        self.assertEqual(roic(20,100),.2)
        self.assertEqual(free_cash_flow(50,30),20)
        self.assertEqual(runway(60,5),12)
        self.assertIsNone(runway(60,0))
    def test_dcf_perpetuity(self):
        self.assertAlmostEqual(dcf([10,10],.1,0,5,15)["equity_value"],90)
        with self.assertRaises(ValueError):
            dcf([10],.1,.1)
    def test_scenario(self):
        r=scenario(100,1000,.2,.1,25,.25,5)
        self.assertEqual(r["share_multiple"],4)
        self.assertEqual(len(sensitivity(100,1000,[.1,.2],[.1,.2],25,0,5)),4)
    def test_gate(self):
        self.assertEqual(assess({"x":100},{"x":5},["confirmed"])["gate"],"hold")
        self.assertEqual(assess({"x":100},{"x":5},[])["gate"],"hold")
        self.assertEqual(assess({"x":100},{"x":5},["clear"])["gate"],"review")
    def test_evidence(self):
        s={"id":"S1","url":"https://example.com","published":"2025-01-01","accessed":"2026-01-01","locator":"p.1"}
        c={"id":"C1","kind":"fact","text":"synthetic","source_ids":["S1"]}
        r={"as_of":"2025-02-01","sources":[s],"claims":[c]}
        self.assertEqual(validate(r),[])
        s["published"]="2025-03-01"
        self.assertTrue(validate(r))
        c["source_ids"]=["missing"]
        self.assertTrue(any("unresolved" in e for e in validate(r)))
