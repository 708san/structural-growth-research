import json
import unittest
from pathlib import Path
from analysis.linked_finance import linked_finance
from analysis.run import run

OP={"year":1,"revenue":200,"cash_operating_contribution":100,"capex":20,"working_capital_increase":5}
ROW={"depreciation":10,"debt_draw":0,"debt_repayment":0,"equity_raise":0,"minimum_cash":5,"interest_rate":0.1,"tax_rate":0.25,"issue_price":0}
def calc(ops=None,rows=None,**kw):
    args=dict(initial_cash=30,initial_debt=20,initial_ppe=100,initial_shares=10,current_cap=200,terminal_pe=20)
    args.update(kw)
    return linked_finance(ops if ops is not None else [OP],years=rows if rows is not None else [ROW],**args)
def example():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/linked-finance-synthetic-v2.json").read_text(encoding="utf-8"))

class LinkedFinanceTests(unittest.TestCase):
    def test_profit_and_cash_bridge(self):
        out=calc()
        a=out["years"][0]
        self.assertEqual(a["modeled_operating_profit"],90)
        self.assertEqual(a["interest"],2)
        self.assertEqual(a["tax"],22)
        self.assertEqual(a["modeled_net_profit"],66)
        self.assertEqual(a["cash_flow_before_financing"],51)
        self.assertEqual(a["cash_end"],81)
        self.assertEqual(a["net_ppe_end"],110)
        self.assertEqual(out["valuation"]["future_cap"],1320)
        self.assertAlmostEqual(out["valuation"]["share_multiple"],6.6)

    def test_debt_and_dilution(self):
        a=calc(rows=[dict(ROW,debt_repayment=10,equity_raise=10,issue_price=5)])
        r=a["years"][0]
        self.assertEqual(r["debt_end"],10)
        self.assertEqual(r["interest"],1.5)
        self.assertEqual(r["shares_end"],12)
        self.assertAlmostEqual(r["original_ownership_fraction"],10/12)

    def test_capex_not_double_counted(self):
        a=calc(ops=[dict(OP,capex=0)])["years"][0]
        b=calc()["years"][0]
        self.assertEqual(a["cash_end"]-b["cash_end"],20)
        self.assertEqual(a["modeled_net_profit"],b["modeled_net_profit"])

    def test_shortfall_and_stop(self):
        op=dict(OP,cash_operating_contribution=-100)
        out=calc(ops=[op,dict(OP,year=2)],rows=[ROW,ROW])
        self.assertEqual(out["status"],"cash_shortfall")
        self.assertEqual(len(out["years"]),1)
        self.assertIsNone(out["valuation"])

    def test_reserve_breach_not_erased(self):
        out=calc(ops=[OP,dict(OP,year=2)],rows=[dict(ROW,minimum_cash=100),ROW])
        self.assertEqual(out["status"],"below_reserve")
        self.assertEqual(out["first_reserve_gap_year"],1)
        self.assertIsNone(out["valuation"])

    def test_negative_profit_funded(self):
        out=calc(ops=[dict(OP,cash_operating_contribution=5)],initial_cash=100)
        self.assertEqual(out["status"],"modeled_funded")
        self.assertEqual(out["valuation_status"],"nonpositive_profit")
        self.assertIsNone(out["valuation"])
        self.assertEqual(out["years"][0]["tax"],0)

    def test_invalid_financing(self):
        for r in [dict(ROW,debt_repayment=21),dict(ROW,depreciation=121),dict(ROW,tax_rate=1.1),dict(ROW,equity_raise=1),dict(ROW,debt_draw=True),dict(ROW,interest_rate=float("nan"))]:
            with self.subTest(r=r),self.assertRaises(ValueError):
                calc(rows=[r])

    def test_entire_horizon_validated(self):
        with self.assertRaises(ValueError):
            calc(ops=[dict(OP,cash_operating_contribution=-100),dict(OP,year=2)],rows=[ROW,dict(ROW,tax_rate=2)])

    def test_integration(self):
        out=run(example())
        op,finance=out["models"]
        self.assertEqual(finance["result"]["source_model_index"],0)
        self.assertEqual(finance["periods"],op["periods"])
        self.assertEqual(finance["result"]["status"],"modeled_funded")
        self.assertEqual(finance["result"]["years"][0]["revenue"],op["result"]["years"][0]["revenue"])
        self.assertEqual(finance["result"]["years"][1]["shares_end"],12)
        self.assertEqual(out["assessment"]["gate"],"hold")

    def test_source_and_scope(self):
        for k,v in [("source_model_index",1),("source_model_index",True),("scope","segment")]:
            d=example()
            d["models"][1][k]=v
            with self.assertRaises(ValueError):
                run(d)
        d=example()
        d["models"][0].pop("scope")
        with self.assertRaises(ValueError):
            run(d)

    def test_periods_and_units(self):
        for key,value in [("unit","USD:millions"),("period_start","2025-12-30")]:
            d=example()
            oid=d["models"][1]["inputs"]["initial_cash"]["observation_id"]
            next(o for o in d["observations"] if o["id"]==oid)[key]=value
            with self.assertRaises(ValueError):
                run(d)
        d=example()
        oid=d["models"][1]["inputs"]["terminal_pe"]["observation_id"]
        next(o for o in d["observations"] if o["id"]==oid)["period_start"]="2027-12-31"
        with self.assertRaises(ValueError):
            run(d)

    def test_integrated_funding_hold(self):
        d=example()
        oid=d["models"][1]["inputs"]["years"][0]["minimum_cash"]["observation_id"]
        next(o for o in d["observations"] if o["id"]==oid)["value"]=10000
        out=run(d)
        self.assertEqual(out["assessment"]["gate"],"hold")
        self.assertIsNone(out["models"][1]["result"]["valuation"])
