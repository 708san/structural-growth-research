import json
import unittest
from pathlib import Path
from analysis.discovery_trace import plan_hash,trace

def fixture():
    return json.loads((Path(__file__).resolve().parents[1]/"examples/discovery-trace-synthetic.json").read_text(encoding="utf-8"))

class DiscoveryTraceTests(unittest.TestCase):
    def test_hash_independent_of_results(self):
        d=fixture()
        h=plan_hash(d)
        d["entities"][0]["reason"]="changed"
        self.assertEqual(plan_hash(d),h)
        r=trace(d,h)
        self.assertTrue(r["plan_hash_checked"])
        self.assertFalse(r["entity_trace"][0]["customer_document"])

    def test_changed_plan_rejected(self):
        d=fixture()
        h=plan_hash(d)
        d["scope"].pop()
        with self.assertRaises(ValueError):
            trace(d,h)

    def test_missing_url_trace(self):
        d=fixture()
        d["attempts"][0]["urls"].append("https://example.org/other")
        with self.assertRaises(ValueError):
            trace(d)

    def test_uninspected_url_rejected(self):
        d=fixture()
        d["inspected_sources"][0]["url"]="https://example.org/other"
        with self.assertRaises(ValueError):
            trace(d)

    def test_missing_entity_trace(self):
        d=fixture()
        d["entity_evidence"]=[]
        with self.assertRaises(ValueError):
            trace(d)

    def test_parent_mapping_requires_evidence(self):
        d=fixture()
        d["entity_evidence"][0]["relation"]="parent_mapping"
        with self.assertRaises(ValueError):
            trace(d)
        d["entity_evidence"][0].update(mapping_source_id="doc1",mapping_reason="Fictional parent relation")
        self.assertEqual(trace(d)["entity_trace"][0]["evidence_count"],1)

    def test_listing_requires_inspection(self):
        d=fixture()
        d["entities"][0].update(listing="listed",exchange="fiction",ticker="F",listing_source="https://example.org/other")
        with self.assertRaises(ValueError):
            trace(d)

    def test_customer_role_distinction(self):
        d=fixture()
        d["inspected_sources"][0]["kind"]="customer"
        d["entity_evidence"][0]["relation"]="unknown"
        self.assertFalse(trace(d)["entity_trace"][0]["customer_document"])
        d["entity_evidence"][0]["relation"]="direct"
        self.assertTrue(trace(d)["entity_trace"][0]["customer_document"])

    def test_bad_stage_rejected(self):
        d=fixture()
        d["entity_evidence"][0]["stage"]="guaranteed_profit"
        with self.assertRaises(ValueError):
            trace(d)
