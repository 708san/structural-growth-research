import copy
import json
import unittest
from pathlib import Path
from analysis.industry import supply_response, recurring_base
from analysis.run import run

SUPPLY={"demand":120,"company_additions":0,"company_retirements":0,"other_additions":0,"other_retirements":0,"reference_price":10,"variable_cost":6,"fixed_cash_cost":20,"capex":0,"working_capital_increase":0,"price_response":1,"company_price_multiplier":1}
RECURRING={"new_installs":20,"retirement_rate":0.1,"retention_rate":0.9,"activation_rate":0.2,"attach_rate":0.5,"equipment_price":10,"equipment_cost":6,"service_fee":2,"service_cost":0.5,"consumables_revenue":1,"consumables_cost":0.4,"fixed_cash_cost":20,"capex":5,"working_capital_increase":0}
def example():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/industry-synthetic-v2.json").read_text(encoding="utf-8"))

class IndustryTests(unittest.TestCase):
    def test_supply_shortage_then_surplus(self):
        a,b=supply_response(20,80,[SUPPLY,dict(SUPPLY,demand=130,other_additions=60)])["years"]
        self.assertEqual(a["unmet_demand"],20)
        self.assertEqual(a["company_volume"],20)
        self.assertEqual(a["company_price"],12)
        self.assertEqual(a["cash_operating_contribution"],100)
        self.assertEqual(b["unused_capacity"],30)
        self.assertAlmostEqual(b["company_price"],8.125)
        self.assertAlmostEqual(b["company_volume"],16.25)
        self.assertAlmostEqual(b["cash_operating_contribution"],14.53125)

    def test_capex_and_working_capital(self):
        a=supply_response(20,80,[dict(SUPPLY,capex=25,working_capital_increase=-5)])["years"][0]
        self.assertEqual(a["pre_tax_pre_financing_cash_proxy"],80)

    def test_zero_demand_and_no_company(self):
        a=supply_response(0,80,[dict(SUPPLY,demand=0)])["years"][0]
        self.assertEqual(a["revenue"],0)
        self.assertIsNone(a["company_utilization"])
        self.assertIsNone(a["cash_operating_margin"])

    def test_zero_response_constant_price(self):
        a=supply_response(20,80,[dict(SUPPLY,demand=0,price_response=0)])["years"][0]
        self.assertEqual(a["industry_price"],10)

    def test_invalid_supply(self):
        for row in [dict(SUPPLY,company_retirements=21),dict(SUPPLY,other_retirements=81),dict(SUPPLY,price_response=-1),dict(SUPPLY,reference_price=0),dict(SUPPLY,demand=True),dict(SUPPLY,capex=float("nan")),dict(SUPPLY,company_retirements=20,other_retirements=80)]:
            with self.subTest(row=row),self.assertRaises(ValueError):
                supply_response(20,80,[row])

    def test_recurring_stock_flow(self):
        a=recurring_base(100,60,[RECURRING])["years"][0]
        self.assertAlmostEqual(a["closing_installed"],110)
        self.assertAlmostEqual(a["retained_paid"],48.6)
        self.assertAlmostEqual(a["activated_paid"],7.2)
        self.assertAlmostEqual(a["attached_paid"],10)
        self.assertAlmostEqual(a["closing_paid"],65.8)
        self.assertAlmostEqual(a["average_paid"],62.9)
        self.assertAlmostEqual(a["recurring_revenue"],188.7)
        self.assertAlmostEqual(a["revenue"],388.7)
        self.assertAlmostEqual(a["cash_operating_contribution"],192.09)
        self.assertAlmostEqual(a["pre_tax_pre_financing_cash_proxy"],187.09)

    def test_recurring_no_installations(self):
        a=recurring_base(100,60,[dict(RECURRING,new_installs=0,retirement_rate=0,retention_rate=1,activation_rate=0)])["years"][0]
        self.assertEqual(a["equipment_revenue"],0)
        self.assertEqual(a["recurring_revenue"],180)
        self.assertEqual(a["recurring_share"],1)

    def test_churn_not_reactivated(self):
        a=recurring_base(100,60,[dict(RECURRING,new_installs=0,retirement_rate=0,retention_rate=0,activation_rate=1)])["years"][0]
        self.assertEqual(a["closing_paid"],40)

    def test_empty_base(self):
        a=recurring_base(0,0,[dict(RECURRING,new_installs=0)])["years"][0]
        self.assertIsNone(a["paid_penetration"])
        self.assertIsNone(a["recurring_share"])

    def test_invalid_recurring(self):
        for row in [dict(RECURRING,attach_rate=1.1),dict(RECURRING,retirement_rate=-0.1),dict(RECURRING,service_fee=float("inf"))]:
            with self.subTest(row=row),self.assertRaises(ValueError):
                recurring_base(100,60,[row])
        with self.assertRaises(ValueError):
            recurring_base(100,101,[RECURRING])

    def test_integration_and_hold(self):
        out=run(example())
        self.assertEqual(out["assessment"]["gate"],"hold")
        self.assertEqual(len(out["models"]),2)
        for model in out["models"]:
            self.assertEqual(len(model["periods"]),3)
            self.assertEqual(len(model["result"]["years"]),3)
            self.assertEqual(model["observation_kinds"]["years"][0][next(iter(model["observation_kinds"]["years"][0]))],"analyst_assumption")
        self.assertAlmostEqual(out["models"][0]["result"]["years"][1]["cash_operating_contribution"],14.53125)
        self.assertEqual(len(out["input_sha256"]),64)

    def test_reject_v1(self):
        d=example()
        d["schema_version"]=1
        with self.assertRaises(ValueError):
            run(d)

    def test_wrong_unit_and_entity(self):
        for key,value in [("unit","wrong"),("entity","other"),("metric","other")]:
            d=example()
            d["observations"][0][key]=value
            with self.assertRaises(ValueError):
                run(d)

    def test_wrong_opening_date(self):
        d=example()
        d["observations"][0]["period_start"]="2025-12-30"
        with self.assertRaises(ValueError):
            run(d)

    def test_mixed_period_and_actual_future(self):
        for key,value in [("period_start","2026-01-02"),("kind","actual")]:
            d=example()
            oid=d["models"][0]["inputs"]["years"][0]["demand"]["observation_id"]
            next(o for o in d["observations"] if o["id"]==oid)[key]=value
            with self.assertRaises(ValueError):
                run(d)

    def test_wrong_quantity_scale(self):
        d=example()
        d["models"][0]["quantity_unit"]="different_unit"
        with self.assertRaises(ValueError):
            run(d)
