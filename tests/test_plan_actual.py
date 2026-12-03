import unittest
import json
from pathlib import Path
from analysis.plan_actual import compare

class PlanActualTest(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).resolve().parents[1]/"validation/cases/fluence-guidance.json"
        self.r=json.loads(p.read_text(encoding="utf-8"))
    def test_real_disclosures(self):
        r=compare(self.r["plan"],self.r["actual"])
        self.assertEqual(r["range_status"],"below")
        self.assertAlmostEqual(r["midpoint"],4000)
        self.assertAlmostEqual(r["actual_to_midpoint"],.5657075)
        self.assertAlmostEqual(r["deviation_from_midpoint"],-1737.17)
    def test_scope(self):
        self.r["actual"]["scope"]="segment"
        with self.assertRaises(ValueError): compare(self.r["plan"],self.r["actual"])
    def test_lookahead(self):
        self.r["plan"]["published"]="2025-11-25"
        with self.assertRaises(ValueError): compare(self.r["plan"],self.r["actual"])
    def test_zero_midpoint(self):
        self.r["plan"].update(low=-1,high=1)
        self.assertIsNone(compare(self.r["plan"],self.r["actual"])["actual_to_midpoint"])
