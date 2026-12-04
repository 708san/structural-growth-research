import json
import unittest
from pathlib import Path
from analysis.capital_structure import economic_equity
from analysis.engine import free_cash_flow
from analysis.reverse import implied_growth

DATA=Path(__file__).resolve().parents[1]/"validation/data/fluence-capital-public.json"

class CapitalStructureTests(unittest.TestCase):
    def test_equal_date_basic_proxy(self):
        r=economic_equity(20,100,50,1,"2025-12-31","2025-12-31","2025-12-31")
        self.assertEqual(r["listed_equity"],2000)
        self.assertEqual(r["economic_equity_proxy"],3000)
        self.assertEqual(r["status"],"same_date_basic_proxy")

    def test_no_external_units(self):
        r=economic_equity(20,100,0,1,"2025-12-31","2025-12-31","2025-12-31")
        self.assertEqual(r["listed_equity"],r["economic_equity_proxy"])

    def test_nonunit_exchange_ratio(self):
        r=economic_equity(20,100,50,2,"2025-12-31","2025-12-31","2025-12-31")
        self.assertEqual(r["equivalent_basic_shares"],200)

    def test_invalid_and_future(self):
        good=dict(price=20,listed_shares=100,exchangeable_units=50,exchange_ratio=1,price_date="2025-12-31",share_date="2025-12-31",as_of="2025-12-31")
        for change in ({"price":0},{"listed_shares":True},{"exchangeable_units":None},{"exchangeable_units":-1},{"exchange_ratio":0},{"share_date":"2026-01-01"},{"price_date":"20251231"}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                economic_equity(**dict(good,**change))

    def test_public_bridge_and_reverse_sensitivity(self):
        d=json.loads(DATA.read_text(encoding="utf-8"))
        b=economic_equity(**d["bridge"])
        self.assertEqual(b["equivalent_basic_shares"],182868642)
        self.assertAlmostEqual(b["listed_equity"]/1e6,2598.48766166)
        self.assertAlmostEqual(b["economic_equity_proxy"]/1e6,3617.14173876)
        self.assertEqual(b["share_age_days"],41)
        self.assertEqual(b["status"],"mixed_date_basic_proxy")
        f,s=d["financial"],d["sensitivity"]
        values=[]
        for margin in s["normalized_fcff_margins"]:
            r=implied_growth(f["revenue"],margin,s["years"],s["wacc"],s["terminal_growth"],f["cash"],f["debt_principal"],b["economic_equity_proxy"]/1e6)
            self.assertEqual(r["status"],"solved")
            self.assertAlmostEqual(r["equity_value"],b["economic_equity_proxy"]/1e6,places=5)
            values.append({"margin":margin,"growth":r["implied_growth"],"terminal_revenue":r["terminal_revenue"]})
        self.assertGreater(values[0]["growth"],values[1]["growth"])
        self.assertGreater(values[1]["growth"],values[2]["growth"])
        print("PUBLIC CAPITAL BRIDGE",json.dumps({"listed_usd_m":b["listed_equity"]/1e6,"economic_proxy_usd_m":b["economic_equity_proxy"]/1e6,"share_age_days":b["share_age_days"],"reverse":values}))

    def test_fcf_definition_difference(self):
        f=json.loads(DATA.read_text(encoding="utf-8"))["financial"]
        self.assertAlmostEqual(free_cash_flow(f["operating_cf"],f["ppe_purchase"]),-160.422)
        self.assertAlmostEqual(free_cash_flow(f["operating_cf"],f["ppe_purchase"]+f["software_capex"]),-175.337)
