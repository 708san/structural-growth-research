import json
import unittest
from pathlib import Path
from analysis.intake import prepare
from analysis.engine import free_cash_flow
from analysis.run import run
from analysis.rounding import ratio_check

ROOT=Path(__file__).resolve().parents[1]/"validation/data"
def fixture():
    d,b=(json.loads((ROOT/f"mobileye-9m25-{x}.json").read_text(encoding="utf-8")) for x in ("draft","intake"))
    return prepare(d,b)

class MobileyeIntegration(unittest.TestCase):
    def test_intake(self):
        p=fixture()
        self.assertEqual((p["normalized"],p["missing"]),(16,1))
        self.assertEqual(run(p["record"])["assessment"]["gate"],"hold")
        self.assertEqual(run(p["record"])["review"]["status"],"not_reviewed")

    def test_operating_cash_and_adjustments(self):
        o={v["id"]:v["value"] for v in fixture()["record"]["observations"]}
        self.assertAlmostEqual(o["N1"]/o["N2"]-1,284/1164)
        self.assertEqual(free_cash_flow(o["N5"],o["N6"]),437)
        self.assertEqual(o["N4"]+o["N8"]+o["N9"],o["N10"])
        self.assertLess(o["N4"],0)
        self.assertGreater(o["N10"],0)

    def test_reported_price_rounding(self):
        o={v["id"]:v["intake_provenance"]["raw_value"] for v in fixture()["record"]["observations"]}
        for a,b,c in (("N11","N12","N13"),("N14","N15","N16")):
            self.assertTrue(ratio_check(o[a],"1",o[b],".1",o[c],".1")["compatible"])
        self.assertFalse(ratio_check("478","1","9.2",".1","55",".1")["compatible"])

    def test_signed_and_invalid_rounding(self):
        self.assertTrue(ratio_check("-10","1","2",".1","-5",".1")["compatible"])
        self.assertFalse(ratio_check("-10","1","2",".1","-8",".1")["compatible"])
        for args in (("1","0","2","1","1","1"),("1","1","0","1","1","1"),("NaN","1","2","1","1","1")):
            with self.subTest(args=args),self.assertRaises(ValueError):
                ratio_check(*args)
