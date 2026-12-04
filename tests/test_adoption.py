import json
import unittest
from pathlib import Path
from analysis.adoption import market_adoption, competitive_capture
from analysis.run import run

A={"new_eligible":0,"market_exit_rate":0,"retirement_rate":0.1,"renewal_rate":0.8,"conversion_rate":0.2}
C={"share_retention":0.6,"share_conquest":0,"premium_retention":0.5,"premium_addition":0,"market_price_change":-0.1,"company_capacity":100,"variable_cost":4,"fixed_cash_cost":20,"capex":0,"working_capital_increase":0}
def example():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/adoption-synthetic-v2.json").read_text(encoding="utf-8"))

class AdoptionTests(unittest.TestCase):
    def test_stock_flow(self):
        r=market_adoption(1000,100,[A])["years"][0]
        self.assertAlmostEqual(r["converted"],180)
        self.assertAlmostEqual(r["renewed"],8)
        self.assertAlmostEqual(r["demand"],188)
        self.assertAlmostEqual(r["closing_adopted"],278)
        self.assertAlmostEqual(r["penetration"],.278)

    def test_saturation_and_replacement(self):
        r=market_adoption(100,100,[dict(A,renewal_rate=1)])["years"][0]
        self.assertEqual(r["converted"],0)
        self.assertEqual(r["demand"],10)
        self.assertEqual(r["closing_adopted"],100)

    def test_no_double_conversion(self):
        r=market_adoption(100,100,[dict(A,retirement_rate=1,renewal_rate=0,conversion_rate=1)])["years"][0]
        self.assertEqual(r["closing_adopted"],0)
        self.assertEqual(r["demand"],0)

    def test_market_exit(self):
        r=market_adoption(100,50,[dict(A,market_exit_rate=.5,new_eligible=10,retirement_rate=0,conversion_rate=0)])["years"][0]
        self.assertEqual(r["closing_eligible"],60)
        self.assertEqual(r["closing_adopted"],25)
        self.assertEqual(r["exited_adopted"],25)

    def test_empty_market(self):
        r=market_adoption(0,0,[A])["years"][0]
        self.assertIsNone(r["penetration"])
        self.assertEqual(r["demand"],0)

    def test_invalid_adoption(self):
        with self.assertRaises(ValueError):
            market_adoption(100,101,[A])
        for r in [dict(A,conversion_rate=1.1),dict(A,new_eligible=-1),dict(A,renewal_rate=True),dict(A,market_exit_rate=float("nan"))]:
            with self.subTest(r=r),self.assertRaises(ValueError):
                market_adoption(100,10,[r])

    def test_capture_and_premium_erosion(self):
        m=market_adoption(1000,100,[A,A,A])["years"]
        r=competitive_capture(.5,10,.5,[C,C,C],m)["years"]
        self.assertAlmostEqual(r[0]["order_share"],.3)
        self.assertAlmostEqual(r[0]["premium"],.25)
        self.assertAlmostEqual(r[0]["company_price"],11.25)
        self.assertAlmostEqual(r[0]["company_volume"],56.4)
        self.assertAlmostEqual(r[0]["cash_operating_contribution"],388.9)
        self.assertLess(r[2]["revenue"],r[0]["revenue"])
        self.assertGreater(m[2]["closing_adopted"],m[0]["closing_adopted"])

    def test_capacity_and_zero_demand(self):
        r=competitive_capture(.5,10,.5,[dict(C,company_capacity=10)],[{"year":1,"demand":100}])["years"][0]
        self.assertEqual(r["company_volume"],10)
        self.assertAlmostEqual(r["unfilled_orders"],20)
        r=competitive_capture(.5,10,.5,[C],[{"year":1,"demand":0}])["years"][0]
        self.assertIsNone(r["company_volume_over_market_demand"])
        self.assertIsNone(r["cash_operating_margin"])

    def test_invalid_capture(self):
        for row in [dict(C,share_retention=1.1),dict(C,market_price_change=-1),dict(C,variable_cost=-1),dict(C,capex=float("inf"))]:
            with self.subTest(row=row),self.assertRaises(ValueError):
                competitive_capture(.5,10,.5,[row],[{"year":1,"demand":100}])
        with self.assertRaises(ValueError):
            competitive_capture(.5,10,.5,[C],[])

    def test_end_to_end(self):
        out=run(example())
        m,c,f=out["models"]
        self.assertEqual(m["periods"],c["periods"])
        self.assertEqual(c["periods"],f["periods"])
        self.assertEqual(c["result"]["source_model_index"],0)
        self.assertEqual(f["result"]["source_model_index"],1)
        self.assertAlmostEqual(c["result"]["years"][0]["demand"],188)
        self.assertAlmostEqual(f["result"]["years"][0]["revenue"],c["result"]["years"][0]["revenue"])
        self.assertEqual(out["assessment"]["gate"],"hold")

    def test_invalid_source(self):
        for key,value in [("source_model_index",1),("source_model_index",True),("market_id","other"),("quantity_unit","other")]:
            d=example()
            d["models"][1][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                run(d)
        d=example()
        d["models"][2]["source_model_index"]=0
        with self.assertRaises(ValueError):
            run(d)

    def test_period_unit_and_kind(self):
        for key,value in [("unit","ratio"),("period_start","2026-01-02"),("kind","actual")]:
            d=example()
            oid=d["models"][1]["inputs"]["years"][0]["market_price_change"]["observation_id"]
            next(o for o in d["observations"] if o["id"]==oid)[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                run(d)
