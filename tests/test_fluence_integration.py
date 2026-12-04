"""Public source regression, not an investment forecast or independent assessment."""
import json
import unittest
from pathlib import Path
from analysis.intake import prepare
from analysis.run import run
from analysis.engine import free_cash_flow,cagr
from analysis.plan_actual import compare

ROOT=Path(__file__).resolve().parents[1]/"validation/data"
def fixture():
    draft,batch=(json.loads((ROOT/f"fluence-fy25-{name}.json").read_text(encoding="utf-8")) for name in ("draft","intake"))
    return prepare(draft,batch)

class FluenceIntegration(unittest.TestCase):
    def test_strict_intake_and_unassessed_gate(self):
        p=fixture()
        self.assertEqual((p["normalized"],p["missing"]),(17,1))
        self.assertEqual(run(p["record"])["assessment"]["gate"],"hold")
        self.assertEqual(run(p["record"])["review"]["status"],"not_reviewed")
        self.assertEqual(run(p["record"])["models"],[])
        self.assertNotIn("N18",{o["id"] for o in p["record"]["observations"]})

    def test_disaggregated_sales_and_cash(self):
        o={r["id"]:r["value"] for r in fixture()["record"]["observations"]}
        self.assertAlmostEqual(o["N5"]+o["N6"]+o["N7"],o["N1"])
        self.assertAlmostEqual(cagr(o["N2"],o["N1"],1),-0.161468219,places=6)
        self.assertAlmostEqual(free_cash_flow(o["N9"],o["N10"]+o["N11"]),-175.337)
        self.assertAlmostEqual((o["N6"]+o["N7"])/o["N1"],0.039980909,places=6)
        self.assertAlmostEqual(o["N12"]+o["N13"],714.630)

    def test_backlog_forecast_not_actual(self):
        p=fixture()
        o={r["id"]:r for r in p["record"]["observations"]}
        self.assertEqual(o["N14"]["kind"],"actual")
        self.assertEqual(o["N15"]["kind"],"company_forecast")
        self.assertEqual(o["N16"]["kind"],"company_forecast")
        self.assertAlmostEqual(o["N14"]["value"]*o["N15"]["value"],2915)
        self.assertAlmostEqual(o["N14"]["value"]*o["N16"]["value"],3180)
        self.assertNotEqual(o["N17"]["metric"],o["N6"]["metric"])

    def test_original_plan_actual(self):
        core=dict(metric="revenue",unit="USD:millions",period_end="2025-09-30",scope="consolidated",basis="GAAP recognized revenue")
        a=compare(dict(core,published="2024-11-25",low=3600,high=4400),dict(core,published="2025-11-24",value=2262.83))
        self.assertEqual(a["range_status"],"below")
        self.assertAlmostEqual(a["actual_to_midpoint"],.5657075)
