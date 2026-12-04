import copy
import unittest
from analysis.intake import normalize, prepare

def draft():
    return {"schema_version":2,"as_of":"2026-01-01","entity":"X","sources":[],
            "claims":[{"id":"A","kind":"hypothesis","text":"synthetic","source_ids":[]}],"observations":[]}

def batch():
    return {"schema_version":1,"defaults":{"entity":"X","scope":"whole company","definition":"synthetic",
            "kind":"analyst_assumption","period_start":"2026-01-02","period_end":"2027-01-01","claim_ids":["A"],
            "raw_unit":"JPY:thousands","unit":"JPY:millions"},
            "rows":[{"id":"N1","metric":"revenue","raw_value":"2262830"}]}

class IntakeTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(normalize("2262830","USD:thousands","USD:millions"),(2262.83,"2262.830"))
        self.assertEqual(normalize("-244","EUR:millions","EUR:billions"),(-.244,"-0.244"))
    def test_ratio_and_shares(self):
        self.assertEqual(normalize("21.2","percent","ratio")[0],.212)
        self.assertEqual(normalize("-12.3","signed_percent","signed_ratio")[0],-.123)
        self.assertEqual(normalize("10000000","shares:units","shares:millions")[0],10)
    def test_reject_ambiguous_and_mixed(self):
        for raw,s,t in [("1,000","JPY:units","JPY:millions"),("—","JPY:units","JPY:units"),
                        ("1e3","JPY:units","JPY:units"),("100","JPY:units","USD:units"),
                        ("100","shares:units","JPY:units"),("120","percent","ratio"),
                        ("-1","percent","ratio"),("0.1234567890123456789","ratio","ratio")]:
            with self.subTest(raw=raw,s=s,t=t),self.assertRaises(ValueError):
                normalize(raw,s,t)
    def test_prepare_preserves_raw_and_does_not_mutate(self):
        d,b=draft(),batch()
        r=prepare(d,b)
        self.assertEqual(d["observations"],[])
        self.assertEqual(r["record"]["observations"][0]["value"],2262.83)
        self.assertEqual(r["record"]["observations"][0]["intake_provenance"]["raw_value"],"2262830")
        self.assertEqual(r["normalized"],1)
    def test_missing_not_zero(self):
        b=batch()
        b["rows"].append({"id":"N2","metric":"capex","raw_value":None,"missing_reason":"not disclosed","claim_ids":[]})
        r=prepare(draft(),b)
        self.assertEqual(len(r["record"]["observations"]),1)
        self.assertEqual(r["missing"],1)
        self.assertEqual(r["audit"][1]["status"],"missing")
    def test_duplicate_and_bad_refs(self):
        for updates in [{"entity":"Y"},{"claim_ids":["unknown"]},{"kind":"actual"},{"raw_value":None}]:
            b=batch()
            b["rows"][0].update(updates)
            with self.subTest(updates=updates),self.assertRaises(ValueError):
                prepare(draft(),b)
        b=batch()
        b["rows"].append(copy.deepcopy(b["rows"][0]))
        with self.assertRaises(ValueError):
            prepare(draft(),b)
    def test_existing_id(self):
        d=prepare(draft(),batch())["record"]
        with self.assertRaises(ValueError):
            prepare(d,batch())
