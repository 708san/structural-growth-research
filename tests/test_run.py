import unittest
import json
from pathlib import Path
from copy import deepcopy
from analysis.run import run
from analysis.reverse import implied_growth
from analysis.engine import dcf

class RunTest(unittest.TestCase):
    def setUp(self):
        self.record=json.loads((Path(__file__).resolve().parents[1]/"examples/synthetic.json").read_text(encoding="utf-8"))
    def test_example(self):
        result=run(self.record)
        self.assertEqual(result["assessment"]["gate"],"hold")
        self.assertAlmostEqual(result["models"][0]["result"]["share_multiple"],4)
    def test_missing_risk(self):
        del self.record["risks"]["liquidity"]
        with self.assertRaises(ValueError): run(self.record)
    def test_unit(self):
        self.record["models"][0]["inputs"]["market"]["unit"]="USD:millions"
        with self.assertRaises(ValueError): run(self.record)
    def test_missing_basis(self):
        self.record["models"][0]["inputs"]["market"]["claim_ids"]=["nope"]
        with self.assertRaises(ValueError): run(self.record)
    def test_reverse(self):
        target=dcf([100*1.2**i*.1 for i in range(1,6)],.1,.02)["equity_value"]
        self.assertAlmostEqual(implied_growth(100,.1,5,.1,.02,0,0,target)["implied_growth"],.2)
        self.assertEqual(implied_growth(100,.1,5,.1,.02,0,0,1e20)["status"],"outside_bounds")
