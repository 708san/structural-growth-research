import unittest
import json
from pathlib import Path
from analysis.run import run

class ObservationTest(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((Path(__file__).resolve().parents[1]/"examples/synthetic-v2.json").read_text(encoding="utf-8"))
    def test_v2(self):
        result=run(self.r)
        self.assertAlmostEqual(result["models"][0]["result"]["share_multiple"],4)
        self.assertEqual(result["models"][0]["observation_kinds"]["market"],"analyst_assumption")
        self.assertEqual(result["assessment"]["breakdown"]["external"]["maximum"],25)
        self.assertEqual(result["assessment"]["breakdown"]["enterprise"]["maximum"],65)
    def test_mismatch(self):
        self.r["observations"][0]["entity"]="OTHER"
        with self.assertRaises(ValueError): run(self.r)
    def test_kind(self):
        self.r["observations"][0]["kind"]="actual"
        with self.assertRaises(ValueError): run(self.r)
    def test_future_actual(self):
        self.r["observations"][0]["kind"]="actual"
        self.r["observations"][0]["period_end"]="2030-01-01"
        with self.assertRaises(ValueError): run(self.r)
    def test_inline_rejected(self):
        self.r["models"][0]["inputs"]["market"]={"value":1000,"unit":"JPY:millions","claim_ids":["A1"]}
        with self.assertRaises(ValueError): run(self.r)
    def test_metric(self):
        self.r["models"][0]["inputs"]["market"]=self.r["models"][0]["inputs"]["current_cap"]
        with self.assertRaises(ValueError): run(self.r)
