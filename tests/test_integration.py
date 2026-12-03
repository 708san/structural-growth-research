import unittest
import json
from pathlib import Path
from analysis.run import run
from analysis.evidence import validate

class IntegrationTest(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((Path(__file__).resolve().parents[1]/"examples/synthetic.json").read_text(encoding="utf-8"))
    def test_funding_valuation(self):
        result=run(self.r)
        f=result["models"][1]
        self.assertEqual(f["result"]["status"],"modeled_funded")
        self.assertAlmostEqual(f["result"]["valuation"]["share_multiple"],2.5)
        self.assertEqual(f["basis_kinds"]["terminal_profit"],["hypothesis"])
        self.assertEqual(result["input_sha256"],run(self.r)["input_sha256"])
    def test_shortfall(self):
        self.r["models"][1]["inputs"]["years"][0]["equity_raise"]["value"]=0
        result=run(self.r)
        self.assertEqual(result["models"][1]["result"]["status"],"cash_shortfall")
        self.assertIsNone(result["models"][1]["result"]["valuation"])
        self.assertEqual(result["assessment"]["gate"],"hold")
    def test_share_units(self):
        self.r["models"][1]["inputs"]["initial_shares"]["unit"]="shares:units"
        with self.assertRaises(ValueError): run(self.r)
    def test_hypothesis_cannot_clear_risk(self):
        self.r["risks"]["liquidity"]={"state":"clear","reason":"assumption","claim_ids":["A1"]}
        with self.assertRaises(ValueError): run(self.r)
    def test_malformed_evidence(self):
        self.assertTrue(validate({"as_of":"2025-01-01","sources":[{"id":"S","url":12}],"claims":[]}))
        self.assertTrue(validate({"as_of":"2025-01-01","sources":[],"claims":[{"id":" ","kind":"hypothesis","text":" " }]}))
