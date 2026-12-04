import copy
import json
import unittest
from pathlib import Path
from analysis.calibration import digest, evaluate, validate_plan

ROOT=Path(__file__).resolve().parents[1]/"validation/data"
def fixture():
    return tuple(json.loads((ROOT/f"pilot-guidance-{name}.json").read_text(encoding="utf-8")) for name in ("plan","outcomes"))

def rehash(p,o):
    o["plan_sha256"]=digest(p)

class CalibrationTests(unittest.TestCase):
    def test_real_public_guidance(self):
        p,o=fixture()
        result=evaluate(p,o)
        self.assertEqual(result["observed"],3)
        self.assertEqual(result["paired_baseline"],3)
        self.assertEqual(result["better_than_baseline"],2)
        n,f,m=result["rows"]
        self.assertEqual([r["range_status"] for r in (n,f,m)],["above","below","above"])
        self.assertAlmostEqual(n["deviation_from_midpoint"],3127)
        self.assertAlmostEqual(f["deviation_from_midpoint"],-1065.936)
        self.assertAlmostEqual(m["deviation_from_midpoint"],29)
        self.assertEqual(m["phase"],"ended_not_reported")

    def test_hash_mismatch(self):
        p,o=fixture()
        p["targets"][0]["forecast"]["low"]=1
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_future_forecast_leakage(self):
        p,o=fixture()
        p["targets"][0]["forecast"]["source"]["published"]="2026-01-01"
        rehash(p,o)
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_future_baseline_leakage(self):
        p,o=fixture()
        p["targets"][0]["baseline"]["source"]["published"]="2026-01-01"
        rehash(p,o)
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_missing_outcome_stays_in_denominator(self):
        p,o=fixture()
        a=o["outcomes"][0]
        a.update(status="missing",reason="not available",value=None,source=None)
        r=evaluate(p,o)
        self.assertEqual((r["targets"],r["observed"],r["missing"]),(3,2,1))
        self.assertEqual(r["paired_baseline"],2)
        o["outcomes"].pop(0)
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_wrong_unit_scope_period(self):
        for k,v in [("unit","USD:billions"),("scope","segment"),("period_start","2025-01-01")]:
            p,o=fixture()
            o["outcomes"][0][k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):
                evaluate(p,o)

    def test_outcome_before_cutoff(self):
        p,o=fixture()
        o["outcomes"][2]["source"]["published"]="2025-12-31"
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_baseline_duration_mismatch(self):
        p,o=fixture()
        p["targets"][0]["baseline"]["period_start"]="2024-01-01"
        rehash(p,o)
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_prospective_not_claimed_after_outcome(self):
        p,o=fixture()
        p["mode"]="prospective_candidate"
        rehash(p,o)
        with self.assertRaises(ValueError):
            evaluate(p,o)

    def test_duplicate_target(self):
        p,o=fixture()
        p["targets"].append(dict(p["targets"][0],id="other"))
        with self.assertRaises(ValueError):
            validate_plan(p)

    def test_zero_actual(self):
        p,o=fixture()
        o["outcomes"][0]["value"]=0
        self.assertIsNone(evaluate(p,o)["rows"][0]["absolute_relative_error"])
