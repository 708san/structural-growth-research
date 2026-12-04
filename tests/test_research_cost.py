import json
import unittest
from pathlib import Path
from analysis.research_cost import reconcile,audit
from analysis.run import run

def fixture():
    return json.loads((Path(__file__).resolve().parents[1]/"validation/data/mobileye-rd-2022-24.json").read_text(encoding="utf-8"))

class ResearchCostTests(unittest.TestCase):
    def test_public_three_year_reconciliation(self):
        d=fixture()
        result=audit(d)
        rows=result["periods"]
        self.assertEqual([r["rd_expense_before_identified_offset"] for r in rows],[847,978,1174])
        self.assertEqual([r["days"] for r in rows],[371,364,364])
        self.assertAlmostEqual(rows[-1]["net_expense_to_revenue"],1083/1654)
        self.assertAlmostEqual(rows[-1]["expense_before_offset_to_revenue"],1174/1654)
        self.assertAlmostEqual(rows[-1]["share_compensation_fraction_before_offset"],244/1174)
        self.assertEqual(run(d)["assessment"]["gate"],"hold")
        print("PUBLIC R&D BRIDGE",json.dumps(rows))

    def test_zero_and_negative_net(self):
        r=reconcile(0,-2,3,1)
        self.assertEqual(r["rd_expense_before_identified_offset"],1)
        self.assertIsNone(r["net_expense_to_revenue"])
        self.assertIsNone(reconcile(10,0,0,0)["share_compensation_fraction_before_offset"])

    def test_invalid_amounts(self):
        for args in ((10,1,-1,0),(10,-2,1,0),(10,1,1,3),(True,1,1,0),(10,1,float("nan"),0),(-1,1,0,0)):
            with self.subTest(args=args),self.assertRaises(ValueError):
                reconcile(*args)

    def test_scope_unit_and_metric(self):
        for key,value in (("scope","segment"),("unit","JPY:millions"),("metric","cash_received"),("entity","other"),("definition","new definition"),("period_start","2022-01-01")):
            d=fixture()
            d["observations"][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit(d)

    def test_future_or_assumption_rejected(self):
        d=fixture()
        d["as_of"]="2023-12-31"
        with self.assertRaises(ValueError):
            audit(d)
        d=fixture()
        d["claims"].append(dict(id="H",kind="hypothesis",text="Assumption only",source_ids=[]))
        d["observations"][0].update(kind="analyst_assumption",claim_ids=["H"])
        with self.assertRaises(ValueError):
            audit(d)

    def test_unknown_not_zero_and_duplicate_period(self):
        d=fixture()
        del d["rd_periods"][0]["rd_expense_offset"]
        with self.assertRaises(ValueError):
            audit(d)
        d=fixture()
        d["rd_periods"].append(d["rd_periods"][-1])
        with self.assertRaises(ValueError):
            audit(d)

    def test_explicit_basis_and_source_refs(self):
        d=fixture()
        d["rd_basis"]="gross_expense"
        with self.assertRaises(ValueError):
            audit(d)
        d=fixture()
        d["observations"][0]["claim_ids"]=["missing"]
        with self.assertRaises(ValueError):
            audit(d)
