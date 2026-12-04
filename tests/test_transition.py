import json
import unittest
from pathlib import Path
from analysis.transition import transition
from analysis.run import run

ROW=dict(revenue=100,cash_operating_contribution=20,depreciation=5,capex=5,
         working_capital_increase=0,debt_draw=0,debt_repayment=0,convertible_repayment=0,
         convertible_convert=0,equity_raise=0,late_equity_raise=0,minimum_cash=5,
         debt_rate=.08,convertible_rate=.04,tax_rate=.25,issue_price=0,conversion_price=0)
def calc(rows=None,**kw):
    args=dict(initial_cash=50,initial_debt=0,initial_convertible=40,initial_ppe=100,
              initial_shares=10,current_cap=200,terminal_pe=15)
    args.update(kw)
    return transition(quarters=rows if rows is not None else [ROW]*4,**args)
def example():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/transition-synthetic-v2.json").read_text(encoding="utf-8"))

class TransitionTests(unittest.TestCase):
    def test_profit_cash_and_terminal(self):
        r=calc()
        q=r["quarters"][0]
        self.assertAlmostEqual(q["interest"],.4)
        self.assertAlmostEqual(q["modeled_net_profit"],10.95)
        self.assertAlmostEqual(q["cash_end"],60.95)
        self.assertAlmostEqual(r["terminal_trailing_profit"],43.8)
        self.assertAlmostEqual(r["valuation"]["future_cap"],657)

    def test_late_financing_cannot_rescue_prior_shortfall(self):
        q=dict(ROW,cash_operating_contribution=-60,late_equity_raise=30,issue_price=5)
        r=calc([q,ROW,ROW,ROW])
        self.assertEqual(r["status"],"cash_shortfall")
        self.assertEqual(r["first_negative_cash"]["stage"],"before_closing_financing")
        self.assertEqual(len(r["quarters"]),1)
        self.assertIsNone(r["quarters"][0]["cash_end"])
        self.assertIsNone(r["valuation"])
        q.update(equity_raise=30,late_equity_raise=0)
        r=calc([q,ROW,ROW,ROW])
        self.assertEqual(r["status"],"modeled_funded")
        self.assertEqual(r["quarters"][0]["shares_end"],16)

    def test_conversion_vs_repayment(self):
        q=dict(ROW,convertible_convert=40,conversion_price=10)
        converted=calc([q,ROW,ROW,ROW])
        repaid=calc([dict(ROW,convertible_repayment=40),ROW,ROW,ROW])
        a,b=converted["quarters"][0],repaid["quarters"][0]
        self.assertEqual(a["convertible_end"],0)
        self.assertEqual(b["convertible_end"],0)
        self.assertEqual(a["shares_end"],14)
        self.assertEqual(b["shares_end"],10)
        self.assertAlmostEqual(a["cash_end"]-b["cash_end"],40)
        self.assertEqual(converted["quarters"][1]["interest"],0)
        self.assertAlmostEqual(converted["valuation"]["share_multiple"],converted["valuation"]["future_cap"]/200*10/14)

    def test_reserve_gap_not_erased(self):
        q=dict(ROW,cash_operating_contribution=-40,late_equity_raise=30,issue_price=5,minimum_cash=10)
        r=calc([q,ROW,ROW,ROW])
        self.assertEqual(r["status"],"below_reserve")
        self.assertEqual(r["first_reserve_gap"]["stage"],"before_closing_financing")
        self.assertIsNone(r["valuation"])

    def test_repayment_shortfall(self):
        r=calc([dict(ROW,convertible_repayment=40),ROW,ROW,ROW],initial_cash=5)
        self.assertEqual(r["first_negative_cash"]["stage"],"after_cash_repayments")
        self.assertIsNone(r["quarters"][0]["convertible_end"])

    def test_reject_invalid_even_after_stop(self):
        for bad in (dict(ROW,convertible_convert=30,convertible_repayment=20,conversion_price=10),
                    dict(ROW,convertible_convert=1),dict(ROW,tax_rate=2),
                    dict(ROW,depreciation=200),dict(ROW,debt_repayment=1),
                    dict(ROW,revenue=True),dict(ROW,capex=float("nan"))):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                calc([dict(ROW,cash_operating_contribution=-100),bad,ROW,ROW])

    def test_nonpositive_profit_no_pe(self):
        r=calc([dict(ROW,cash_operating_contribution=4)]*4)
        self.assertEqual(r["status"],"modeled_funded")
        self.assertEqual(r["valuation_status"],"nonpositive_profit")
        self.assertIsNone(r["valuation"])

    def test_strict_integration(self):
        d=example()
        out=run(d)
        model=out["models"][0]
        self.assertEqual(model["kind"],"quarterly_transition")
        self.assertEqual(len(model["periods"]),8)
        self.assertEqual(model["result"]["status"],"modeled_funded")
        self.assertEqual(model["result"]["quarters"][3]["shares_end"],20)
        self.assertAlmostEqual(model["result"]["quarters"][1]["cash_end"],6.2)
        self.assertAlmostEqual(model["result"]["terminal_trailing_profit"],45)
        self.assertAlmostEqual(model["result"]["valuation"]["share_multiple"],1.6875)
        self.assertEqual(out["assessment"]["gate"],"hold")
        self.assertEqual(model["result"]["quarters"][3]["convertible_end"],0)
        print("TRANSITION EXAMPLE",json.dumps({"cash":[q["cash_end"] for q in model["result"]["quarters"]],"profit":[q["modeled_net_profit"] for q in model["result"]["quarters"]],"shares":model["result"]["quarters"][-1]["shares_end"],"valuation":model["result"]["valuation"]}))

    def test_second_quarter_reserve_boundary(self):
        d=example()
        next(o for o in d["observations"] if o["id"]=="Q2_cash_operating_contribution")["value"]=-5
        r=run(d)["models"][0]["result"]
        self.assertEqual(r["status"],"below_reserve")
        self.assertEqual(r["first_reserve_gap"]["quarter"],2)
        self.assertAlmostEqual(r["first_reserve_gap"]["gap"],.8)
        self.assertIsNone(r["valuation"])

    def test_period_unit_and_scope(self):
        for field,value in (("period_start","2026-01-02"),("unit","JPY:millions"),("entity","OTHER")):
            d=example()
            oid=d["models"][0]["inputs"]["quarters"][0]["capex"]["observation_id"]
            next(o for o in d["observations"] if o["id"]==oid)[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                run(d)
        d=example()
        d["models"][0]["scope"]="segment"
        with self.assertRaises(ValueError):
            run(d)

    def test_integrated_gap_strengthens_gate(self):
        d=example()
        d["sources"]=[dict(id="S1",url="https://example.org/fiction",published="2025-12-31",accessed="2025-12-31",locator="fiction")]
        d["claims"].append(dict(id="F1",kind="fact",text="fictional risk test",source_ids=["S1"]))
        for r in d["risks"].values():
            r.update(state="clear",claim_ids=["F1"])
        self.assertEqual(run(d)["assessment"]["gate"],"review")
        oid=d["models"][0]["inputs"]["quarters"][0]["equity_raise"]["observation_id"]
        next(o for o in d["observations"] if o["id"]==oid)["value"]=0
        r=run(d)
        self.assertEqual(r["assessment"]["gate"],"hold")
        self.assertIsNone(r["models"][0]["result"]["valuation"])
