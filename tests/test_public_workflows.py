"""Public documented CLI smoke tests and explicit protected-rubric regression."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from analysis.run import RISK_IDS
from analysis.snapshot import blob_sha

ROOT=Path(__file__).resolve().parents[1]

class PublicWorkflowTests(unittest.TestCase):
    def command(self,*args):
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1")
        p=subprocess.run([sys.executable,"-B","-m",*args],cwd=ROOT,env=env,
                         capture_output=True,text=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)

    def test_documented_run_examples(self):
        for name in ("synthetic.json","industry-synthetic-v2.json","linked-finance-synthetic-v2.json",
                     "adoption-synthetic-v2.json","transition-synthetic-v2.json","consolidated-synthetic-v2.json"):
            with self.subTest(name=name):
                r=self.command("analysis.run","examples/"+name)
                self.assertIn("assessment",r)
                self.assertIn("models",r)

    def test_discovery_and_causal(self):
        self.assertIn("searched_cells",self.command("analysis.discovery","examples/discovery-synthetic.json"))
        self.assertIn("entity_trace",self.command("analysis.discovery_trace","examples/discovery-trace-synthetic.json"))
        self.assertIn("paths",self.command("analysis.causal","examples/causal-synthetic.json"))

    def test_calibration_intake_and_cost(self):
        self.assertIsInstance(self.command("analysis.calibration","validation/data/pilot-guidance-plan.json","validation/data/pilot-guidance-outcomes.json"),dict)
        self.assertIn("record",self.command("analysis.intake","examples/intake-draft-v2.json","examples/intake-batch.json"))
        self.assertEqual(len(self.command("analysis.research_cost","validation/data/mobileye-rd-2022-24.json")["periods"]),3)

    def test_quality_and_continuity(self):
        self.assertEqual(self.command("analysis.quality","pilot","validation/data")["observation_count"],55)
        self.assertEqual(self.command("analysis.continuity","init")["events"],[])

    def test_protected_rubric_and_risk_ids(self):
        # Baseline observed from the original pilot commit 43b431f, not generated from candidate.
        self.assertEqual(blob_sha((ROOT/"methodology/rubric.json").read_bytes()),"4478be563e8107c3f50a90dbe52b8a040c878958")
        self.assertEqual(RISK_IDS,{"liquidity","accounting","shareholder","technology","rights","regulation"})

    def test_development_entrypoint_present(self):
        for name in ("DEVELOP.md","AGENTS.md","OPERATIONS.md","docs/design.md",
                     "validation/acceptance-matrix.md","STATUS.md","PROJECT_INSTRUCTIONS.md"):
            self.assertTrue((ROOT/name).is_file(),name)
