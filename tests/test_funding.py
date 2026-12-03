import unittest
from analysis.funding import funding_path

def year(**changes):
    y=dict(revenue=100,gross_margin=.4,cash_opex=60,capex=10,working_capital_increase=5,cash_tax=0,cash_interest=0,debt_net_flow=0,equity_raise=0,issue_price=0,minimum_cash=5)
    y.update(changes)
    return y

class FundingTest(unittest.TestCase):
    def test_shortfall(self):
        r=funding_path(20,10,[year(),year()])
        self.assertEqual(r["status"],"cash_shortfall")
        self.assertEqual(len(r["years"]),1)
        self.assertEqual(r["years"][0]["cash_end"],-15)
    def test_dilution_and_recovery(self):
        r=funding_path(20,10,[year(equity_raise=40,issue_price=4),year(revenue=300)])
        self.assertEqual(r["status"],"modeled_funded")
        self.assertEqual(r["years"][0]["original_ownership_fraction"],.5)
        self.assertEqual(r["first_cash_surplus_year"],2)
    def test_reserve(self):
        self.assertEqual(funding_path(38,10,[year()])["status"],"below_reserve")
    def test_invalid_issue(self):
        with self.assertRaises(ValueError):
            funding_path(20,10,[year(equity_raise=10)])
