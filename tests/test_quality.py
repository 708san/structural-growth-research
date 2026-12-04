import copy
import json
import unittest
from pathlib import Path
from analysis.quality import pilot_readiness,compare_reviews,fingerprint,validate_plan

DATA=Path(__file__).resolve().parents[1]/"validation/data"

def plan():
    return json.loads((DATA/"paired-research-plan.json").read_text(encoding="utf-8"))

def unrun(p):
    return {"schema_version":1,"plan_sha256":fingerprint(p),"reviewer":"synthetic test","review_mode":"self","blinded":False,
            "tasks":[{"id":t["id"],"arms":{a:{"status":"not_run","reason":"Not executed"} for a in ("A","B")}} for t in p["tasks"]]}

def completed(task,label):
    return {"status":"completed","session_id":task["id"]+label,
            "artifact_sha256":fingerprint([task["id"],label]),"elapsed_seconds":300,
            "conditions_match":True,"conditions_note":"Synthetic equal conditions",
            "checks":[{"id":c["id"],"state":"pass","reason":"Synthetic fixture","evidence_locator":"fixture"} for c in task["checks"]]}

class QualityTests(unittest.TestCase):
    def test_public_fixture_readiness(self):
        r=pilot_readiness(DATA)
        self.assertEqual(len(r["cases"]),3)
        self.assertEqual(r["observation_count"],55)
        self.assertEqual(r["intake_missing"],3)
        self.assertEqual((r["ratings_evaluated"],r["ratings_total"]),(0,24))
        self.assertEqual((r["risk_unresolved"],r["risk_total"]),(18,18))
        self.assertEqual(r["model_count"],0)
        self.assertTrue(all(c["risk_gate"]=="hold" and c["review_status"]=="not_reviewed" for c in r["cases"]))

    def test_unrun_not_counted(self):
        p=plan()
        r=compare_reviews(p,unrun(p))
        self.assertEqual((r["paired_tasks"],r["planned_tasks"]),(0,3))
        self.assertNotIn("counts",r["tasks"][0]["arms"]["A"])

    def test_completed_pair_and_omission(self):
        p=plan()
        r=unrun(p)
        t=p["tasks"][0]
        r["tasks"][0]["arms"]={a:completed(t,a) for a in ("A","B")}
        r["tasks"][0]["arms"]["B"]["checks"][0].update(state="omitted",reason="No evidence")
        out=compare_reviews(p,r)
        self.assertEqual(out["paired_tasks"],1)
        self.assertEqual(out["tasks"][0]["arms"]["B"]["counts"]["evidence"]["omitted"],1)

    def test_plan_hash_and_missing_task(self):
        p=plan()
        r=unrun(p)
        p["question"]="changed"
        with self.assertRaises(ValueError):
            compare_reviews(p,r)
        r=unrun(p)
        r["tasks"].pop()
        with self.assertRaises(ValueError):
            compare_reviews(p,r)

    def test_reject_missing_check_or_evidence(self):
        p=plan()
        for mutation in ("check","locator"):
            r=unrun(p)
            arm=completed(p["tasks"][0],"A")
            r["tasks"][0]["arms"]["A"]=arm
            if mutation=="check":
                arm["checks"].pop()
            else:
                arm["checks"][0]["evidence_locator"]=""
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                compare_reviews(p,r)

    def test_no_fake_results_for_blocked(self):
        p=plan()
        r=unrun(p)
        r["tasks"][0]["arms"]["A"]["checks"]=[]
        with self.assertRaises(ValueError):
            compare_reviews(p,r)

    def test_unequal_budget_and_conditions(self):
        p=plan()
        for field,value in (("elapsed_seconds",1801),("conditions_match",False)):
            r=unrun(p)
            r["tasks"][0]["arms"]={a:completed(p["tasks"][0],a) for a in ("A","B")}
            r["tasks"][0]["arms"]["B"][field]=value
            self.assertEqual(compare_reviews(p,r)["paired_tasks"],0)

    def test_duplicate_session_and_artifact(self):
        p=plan()
        for field in ("session_id","artifact_sha256"):
            r=unrun(p)
            arms={a:completed(p["tasks"][0],a) for a in ("A","B")}
            arms["B"][field]=arms["A"][field]
            r["tasks"][0]["arms"]=arms
            with self.assertRaises(ValueError):
                compare_reviews(p,r)
