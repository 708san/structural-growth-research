import unittest
from datetime import date
from analysis.review import review_status,REQUIRED
from analysis.periods import annual_periods

class CompletionTest(unittest.TestCase):
    def test_review_missing(self):
        self.assertEqual(review_status(None,{})["status"],"not_reviewed")
    def test_review_no_evidence(self):
        r={k:{"state":"pass","reason":"checked","claim_ids":["A"]} for k in REQUIRED}
        with self.assertRaises(ValueError): review_status(r,{"A":{"kind":"hypothesis"}})
        self.assertEqual(review_status(r,{"A":{"kind":"fact"}})["status"],"self_reviewed")
        r["macro"]["state"]="fail"
        self.assertEqual(review_status(r,{"A":{"kind":"fact"}})["status"],"failed")
    def test_periods(self):
        obs={"a":{"period_start":"2025-01-01","period_end":"2025-12-31","kind":"analyst_assumption"},"b":{"period_start":"2026-01-01","period_end":"2026-12-31","kind":"company_forecast"}}
        rows=[{"x":{"observation_id":"a"}},{"x":{"observation_id":"b"}}]
        self.assertEqual(len(annual_periods(rows,obs,date(2024,12,31))),2)
        obs["b"]["period_start"]="2026-02-01"
        with self.assertRaises(ValueError): annual_periods(rows,obs,date(2024,12,31))
    def test_mixed(self):
        obs={"a":{"period_start":"2025-01-01","period_end":"2025-12-31","kind":"analyst_assumption"},"b":{"period_start":"2026-01-01","period_end":"2026-12-31","kind":"company_forecast"}}
        with self.assertRaises(ValueError): annual_periods([{"x":{"observation_id":"a"},"y":{"observation_id":"b"}}],obs,date(2024,12,31))
