import json
import unittest
from pathlib import Path
from analysis.metrics import score,target_profit,share_multiple

class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.w=json.loads((Path(__file__).resolve().parents[1]/"methodology/rubric.json").read_text())["weights"]
    def test_full(self):
        self.assertEqual(score(self.w,dict.fromkeys(self.w,5))["earned"],100)
    def test_missing(self):
        r=dict.fromkeys(self.w,None)
        r["macro"]=3
        self.assertEqual(score(self.w,r),{"earned":6,"evaluated_weight":10,"minimum":6,"maximum":96})
    def test_invalid(self):
        for v in (True,float("nan"),6,-1):
            with self.assertRaises(ValueError):
                score(self.w,dict.fromkeys(self.w,v))
    def test_dilution(self):
        self.assertAlmostEqual(target_profit(100,5,25,.2),24)
        self.assertAlmostEqual(share_multiple(100,600,.2),5)
    def test_zero_denominator(self):
        with self.assertRaises(ValueError):
            target_profit(100,5,0)
