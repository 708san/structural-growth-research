import copy
import json
import unittest
from pathlib import Path
from analysis.intake import prepare
from analysis.run import run
from analysis.engine import free_cash_flow
from analysis.partition import reconcile

ROOT=Path(__file__).resolve().parents[1]/"validation/data"
def fixture():
    d,b=(json.loads((ROOT/f"nvidia-q3fy26-{name}.json").read_text(encoding="utf-8")) for name in ("draft","intake"))
    return prepare(d,b)

class NvidiaIntegration(unittest.TestCase):
    def test_intake_and_hold(self):
        p=fixture()
        self.assertEqual((p["normalized"],p["missing"]),(22,1))
        result=run(p["record"])
        self.assertEqual(result["assessment"]["gate"],"hold")
        self.assertEqual(result["review"]["status"],"not_reviewed")

    def test_three_partitions(self):
        d=fixture()["record"]
        for parent,children,dimension in (
                ("N1",["N5","N8","N9","N10","N11"],"end_market"),
                ("N5",["N6","N7"],"end_market"),
                ("N1",["N13","N14"],"segment")):
            r=reconcile(d,parent,children,dimension)
            self.assertEqual(r["status"],"equal")
            self.assertEqual(r["difference"],"0")

    def test_mixed_classification_and_nested_double_count(self):
        d=fixture()["record"]
        for ids in (["N5","N13"],["N5","N6"],["N5","N5"],["N12"],["N1"],["N15"]):
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                reconcile(d,"N1",ids,"end_market")

    def test_incomplete_partition_and_wrong_definition(self):
        d=fixture()["record"]
        r=reconcile(d,"N1",["N5"],"end_market")
        self.assertEqual(r["status"],"below_parent")
        self.assertEqual(r["difference"],"5791")
        for o in d["observations"]:
            if o["id"]=="N5":
                o["definition"]="different accounting definition"
        with self.assertRaises(ValueError):
            reconcile(d,"N1",["N5"],"end_market")

    def test_margin_growth_cash_and_concentration(self):
        o={v["id"]:v["value"] for v in fixture()["record"]["observations"]}
        self.assertAlmostEqual(o["N4"]/o["N1"],36010/57006)
        self.assertAlmostEqual(o["N7"]/o["N12"]-1,5060/3127)
        self.assertAlmostEqual(sum(o["N"+str(i)] for i in range(15,19)),.61)
        self.assertEqual(free_cash_flow(o["N19"],o["N20"]),61772)
        self.assertEqual(free_cash_flow(o["N19"],o["N20"]+o["N21"]),o["N22"])
