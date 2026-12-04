import copy
import json
import unittest
from pathlib import Path
from analysis.causal import audit

ROOT=Path(__file__).resolve().parents[1]
def example():
    return json.loads((ROOT/"examples/causal-synthetic.json").read_text(encoding="utf-8"))

class CausalTests(unittest.TestCase):
    def test_alternative_and_gaps(self):
        r=audit(example())
        self.assertEqual(r["path_count"],2)
        self.assertEqual(len(r["paths"][0]["critical_gaps"]),4)
        self.assertEqual(r["paths"][0]["structural_status"],"gaps_recorded")
        self.assertNotIn("rating",r)

    def test_missing_link_and_wrong_order(self):
        for change in ("missing","order"):
            d=example()
            if change=="missing":
                d["paths"][0]["links"].pop()
            else:
                d["paths"][0]["nodes"].reverse()
            with self.subTest(change=change),self.assertRaises(ValueError):
                audit(d)

    def test_missing_alternative_and_duplicate(self):
        d=example()
        d["paths"].pop()
        with self.assertRaises(ValueError):
            audit(d)
        d=example()
        d["paths"][1]["nodes"]=copy.deepcopy(d["paths"][0]["nodes"])
        d["paths"][1]["links"]=copy.deepcopy(d["paths"][0]["links"])
        with self.assertRaises(ValueError):
            audit(d)

    def test_hypothesis_cannot_be_supported(self):
        d=example()
        d["paths"][0]["links"][0]["state"]="supported"
        with self.assertRaises(ValueError):
            audit(d)

    def test_documented_claim_and_contested(self):
        d=example()
        d["sources"]=[{"id":"S1","url":"https://example.org/fiction","published":"2026-12-01","accessed":"2026-12-04","locator":"fictional test"}]
        d["claims"].append({"id":"F1","kind":"fact","text":"Fictional documented claim","source_ids":["S1"]})
        l=d["paths"][0]["links"][0]
        l.update(state="supported",support=["F1"],unknowns=[])
        self.assertEqual(len(audit(d)["paths"][0]["gaps"]),3)
        l["counter"]=["H1"]
        with self.assertRaises(ValueError):
            audit(d)
        l["state"]="contested"
        self.assertEqual(len(audit(d)["paths"][0]["gaps"]),4)

    def test_unknown_and_missing_falsifier(self):
        for updates in ({"state":"unknown","unknowns":[]},{"falsifier":""},{"support":["missing"]},{"critical":1}):
            d=example()
            d["paths"][0]["links"][0].update(updates)
            with self.subTest(updates=updates),self.assertRaises(ValueError):
                audit(d)

    def test_future_evidence(self):
        d=example()
        d["sources"]=[{"id":"S1","url":"https://example.org/fiction","published":"2026-12-05","accessed":"2026-12-05","locator":"fictional test"}]
        with self.assertRaises(ValueError):
            audit(d)

    def test_no_declared_gaps_not_proof(self):
        d=example()
        d["sources"]=[{"id":"S1","url":"https://example.org/fiction","published":"2026-12-01","accessed":"2026-12-04","locator":"fictional test"}]
        d["claims"].append({"id":"F1","kind":"fact","text":"Fictional documented claim","source_ids":["S1"]})
        for p in d["paths"]:
            for l in p["links"]:
                l.update(state="supported",support=["F1"],unknowns=[])
        r=audit(d)
        self.assertEqual(r["paths"][0]["structural_status"],"no_declared_gaps")
        self.assertIn("no proof",r["limitations"])
