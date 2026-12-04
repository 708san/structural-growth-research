import copy
import json
import unittest
from pathlib import Path
from analysis.consolidation import consolidate,segment_projection
from analysis.run import run

def example():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/consolidated-synthetic-v2.json").read_text(encoding="utf-8"))

def observation(d,oid):
    return next(o for o in d["observations"] if o["id"]==oid)

class ConsolidationTests(unittest.TestCase):
    def test_integrated_consolidation_and_finance(self):
        out=run(example())
        hardware,service,group,fin=out["models"]
        a,b=group["result"]["years"]
        self.assertEqual(a["revenue"],150)
        self.assertEqual(b["revenue"],200)
        self.assertEqual(a["cash_operating_contribution"],35)
        self.assertEqual(b["cash_operating_contribution"],80)
        self.assertEqual((a["capex"],b["capex"]),(17,19))
        self.assertEqual((a["working_capital_increase"],b["working_capital_increase"]),(6,10))
        self.assertAlmostEqual(a["segments"]["service"]["revenue_share"],1/3)
        self.assertEqual(a["pre_tax_pre_financing_cash_proxy"],12)
        self.assertEqual(b["pre_tax_pre_financing_cash_proxy"],51)
        self.assertEqual(fin["result"]["operating_scope"],"declared_consolidated_segments")
        self.assertAlmostEqual(fin["result"]["years"][0]["cash_end"],34.25)
        self.assertAlmostEqual(fin["result"]["years"][1]["cash_end"],66.25)
        self.assertAlmostEqual(fin["result"]["valuation"]["future_cap"],1020)
        self.assertAlmostEqual(fin["result"]["valuation"]["share_multiple"],5.1)
        self.assertEqual(out["assessment"]["gate"],"hold")
        print("CONSOLIDATED EXAMPLE",json.dumps({"group":group["result"]["years"],"finance":fin["result"]}))

    def test_negative_segment_is_not_discarded(self):
        d=example()
        observation(d,"S2_cash_operating_cost")["value"]=140
        out=run(d)["models"][2]["result"]["years"][1]
        self.assertEqual(out["segments"]["service"]["cash_operating_contribution"],-40)
        self.assertEqual(out["cash_operating_contribution"],-20)

    def test_zero_sales_and_signed_working_capital(self):
        p=segment_projection([dict(revenue=0,cash_operating_cost=2,capex=0,working_capital_increase=-3)])["years"]
        r=consolidate({"a":p,"b":p},["a","b"],[dict(corporate_cash_cost=1,corporate_capex=0,corporate_working_capital_increase=0)])["years"][0]
        self.assertIsNone(r["cash_operating_margin"])
        self.assertIsNone(r["segments"]["a"]["revenue_share"])
        self.assertEqual(r["pre_tax_pre_financing_cash_proxy"],1)

    def test_missing_or_duplicate_source(self):
        for ids in ([0,0],[0],[0,2],[False,1],[1,1]):
            d=example()
            d["models"][2]["source_model_indices"]=ids
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                run(d)

    def test_coverage_and_basis(self):
        for key,value in (("expected_segment_ids",["hardware","service","other"]),
                          ("expected_segment_ids",["hardware","hardware"]),
                          ("coverage_claim_ids",[]),("coverage_claim_ids",["missing"]),
                          ("basis","includes_intersegment")):
            d=example()
            d["models"][2][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                run(d)

    def test_source_scope_and_shared_observation(self):
        d=example()
        d["models"][0]["scope"]="whole_company"
        with self.assertRaises(ValueError):
            run(d)
        d=example()
        d["models"][1]["inputs"]["years"][0]["capex"]={"observation_id":"H1_capex"}
        with self.assertRaises(ValueError):
            run(d)
        d=example()
        observation(d,"C1_corporate_cash_cost")["scope"]="segment:hardware"
        with self.assertRaises(ValueError):
            run(d)

    def test_unit_period_and_finance_scope(self):
        for oid,field,value in (("S1_capex","unit","JPY:millions"),
                                ("S1_capex","period_end","2026-12-30"),
                                ("F0_initial_cash","scope","segment:hardware")):
            d=example()
            observation(d,oid)[field]=value
            with self.subTest(oid=oid),self.assertRaises(ValueError):
                run(d)

    def test_segment_cannot_directly_feed_whole_company_finance(self):
        d=example()
        d["models"][3]["source_model_index"]=1
        with self.assertRaises(ValueError):
            run(d)

    def test_funding_hold_preserved(self):
        d=example()
        d["sources"]=[dict(id="S",url="https://example.org/fiction",published="2025-12-31",accessed="2025-12-31",locator="fiction")]
        d["claims"].append(dict(id="F",kind="fact",text="fictional risk evidence",source_ids=["S"]))
        for r in d["risks"].values():
            r.update(state="clear",claim_ids=["F"])
        self.assertEqual(run(d)["assessment"]["gate"],"review")
        observation(d,"C1_corporate_cash_cost")["value"]=1000
        out=run(d)
        self.assertEqual(out["assessment"]["gate"],"hold")
        self.assertIsNone(out["models"][3]["result"]["valuation"])

    def test_invalid_operating_inputs(self):
        for k,v in (("revenue",-1),("capex",-1),("cash_operating_cost",True),("working_capital_increase",float("nan"))):
            a=dict(revenue=10,cash_operating_cost=5,capex=1,working_capital_increase=0)
            a[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):
                segment_projection([a])

    def test_horizon_mismatch(self):
        d=example()
        d["models"][1]["inputs"]["years"].pop()
        with self.assertRaises(ValueError):
            run(d)
