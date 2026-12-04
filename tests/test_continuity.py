import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from analysis.continuity import empty,append,audit,queue,digest

ROOT=Path(__file__).resolve().parents[1]
def fixture(name="initial"):
    return json.loads((ROOT/"examples"/f"continuity-{name}.json").read_text(encoding="utf-8"))

class ContinuityTests(unittest.TestCase):
    def test_append_and_queue(self):
        a=append(empty(),fixture(),None)
        head=a["events"][-1]["sha256"]
        before=queue(a,"2026-03-01",head)
        self.assertEqual(len(before["due"]),1)
        b=append(a,fixture("update"),head)
        after=queue(b,"2026-03-02")
        self.assertEqual(after["event_count"],2)
        self.assertEqual(after["hypothesis_count"],1)
        self.assertEqual(len(after["due"]),0)
        self.assertEqual(after["future"][0]["next_check"],"2026-06-01")
        self.assertEqual(a["events"][0],b["events"][0])
        self.assertEqual(len(a["events"]),1)
        self.assertEqual(after["hypotheses"][0]["state"],"undetermined")

    def test_stale_head_and_modified_history(self):
        a=append(empty(),fixture(),None)
        with self.assertRaises(ValueError):
            append(a,fixture("update"),None)
        head=a["events"][0]["sha256"]
        a["events"][0]["payload"]["thesis"]="modified"
        with self.assertRaises(ValueError):
            audit(a,head)

    def test_truncation_against_external_head(self):
        a=append(empty(),fixture(),None)
        b=append(a,fixture("update"),a["events"][0]["sha256"])
        with self.assertRaises(ValueError):
            audit(a,b["events"][-1]["sha256"])

    def test_missing_monitor_and_changed_condition(self):
        a=append(empty(),fixture(),None)
        for mutation in ("remove","condition","reason"):
            p=fixture("update")
            if mutation=="remove":
                p["monitors"]=[]
            elif mutation=="condition":
                p["monitors"][0]["condition"]="different"
            else:
                p["monitors"][0]["reason"]=fixture()["monitors"][0]["reason"]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                append(a,p,a["events"][-1]["sha256"])

    def test_closure_needs_evidence(self):
        a=append(empty(),fixture(),None)
        p=fixture("update")
        p["monitors"][0].update(state="closed",next_check=None)
        with self.assertRaises(ValueError):
            append(a,p,a["events"][-1]["sha256"])
        p["sources"]=[dict(id="S1",url="https://example.org/fictional",published="2026-03-01",accessed="2026-03-02",locator="synthetic fixture")]
        p["claims"].append(dict(id="F1",kind="fact",text="Fictional closure evidence",source_ids=["S1"]))
        p["monitors"][0]["claim_ids"]=["F1"]
        b=append(a,p,a["events"][-1]["sha256"])
        self.assertEqual(queue(b,"2026-06-01")["due"],[])
        self.assertEqual(queue(b,"2026-06-01")["future"],[])

    def test_evidence_and_time(self):
        for changes in ({"state":"supported"},{"state":"rejected"},{"recorded_on":"2025-12-31"},{"method_commit":"main"},{"support":["not-found"]},{"counter":["A1"]},{"affected_areas":["bad"]}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                append(empty(),dict(fixture(),**changes),None)

    def test_revision_date_entity_reason(self):
        a=append(empty(),fixture(),None)
        for changes in ({"entity":"Y"},{"as_of":"2025-12-31"},{"recorded_on":"2025-12-31"},{"reason":fixture()["reason"]}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                append(a,dict(fixture("update"),**changes),a["events"][-1]["sha256"])

    def test_source_access_after_recording(self):
        p=fixture()
        p["sources"]=[dict(id="S1",url="https://example.org/fictional",published="2026-01-01",accessed="2026-01-02",locator="fiction")]
        with self.assertRaises(ValueError):
            append(empty(),p,None)

    def test_serialization_separate_processes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ledger.json"
            def cli(*args):
                return json.loads(subprocess.check_output([sys.executable,"-m","analysis.continuity",*args],cwd=ROOT,text=True))
            path.write_text(json.dumps(cli("init")),encoding="utf-8")
            a=cli("append",str(path),str(ROOT/"examples/continuity-initial.json"),"--expected-head","EMPTY")
            path.write_text(json.dumps(a),encoding="utf-8")
            head=a["events"][-1]["sha256"]
            q=cli("queue",str(path),"--as-of","2026-03-01","--expected-head",head)
            self.assertEqual(q["due"][0]["monitor_id"],"M-001")
            b=cli("append",str(path),str(ROOT/"examples/continuity-update.json"),"--expected-head",head)
            path.write_text(json.dumps(b),encoding="utf-8")
            self.assertEqual(cli("queue",str(path),"--as-of","2026-06-01")["due"][0]["next_check"],"2026-06-01")
