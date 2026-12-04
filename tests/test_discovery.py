import copy
import unittest
from analysis.discovery import audit

def fixture():
    return {"schema_version": 1, "research_id": "synthetic", "as_of": "2026-01-01",
            "question": "synthetic search", "method_commit": "a"*40, "stop_rule": "one source per cell",
            "scope": [{"id": "s1", "region": "JP", "sector": "water", "route": "customer"},
                      {"id": "s2", "region": "EU", "sector": "grid", "route": "policy"},
                      {"id": "s3", "region": "US", "sector": "medical", "route": "patent"}],
            "attempts": [{"id": "a1", "scope_id": "s1", "state": "searched", "date": "2026-01-01",
                          "query": "synthetic query", "language": "ja", "reason": "inspected source", "urls": ["https://example.org/1"]},
                         {"id": "a2", "scope_id": "s2", "state": "blocked", "date": "2026-01-01",
                          "query": "synthetic query", "language": "en", "reason": "blocked", "urls": []}],
            "entities": [{"id": "e1", "name": "Synthetic Company", "identity": "synthetic:1",
                          "region": "JP", "sector": "water", "decision": "candidate", "listing": "unknown",
                          "reason": "hypothesis", "counterevidence": "competition", "next_check": "contract",
                          "attempt_ids": ["a1"], "previously_known": None}]}

class DiscoveryTests(unittest.TestCase):
    def test_partial_coverage(self):
        r = audit(fixture())
        self.assertEqual(r["searched_fraction"], 1/3)
        self.assertEqual(r["attempted_cells"], 2)
        self.assertEqual(r["unsearched_cells"], ["s2", "s3"])
        self.assertEqual(r["blocked_only_cells"], ["s2"])
        self.assertEqual(r["familiarity_unknown"], 1)
        self.assertEqual(r["new_to_research"], 0)

    def test_repeated_search_does_not_inflate(self):
        d = fixture()
        a = copy.deepcopy(d["attempts"][0])
        a["id"] = "a3"
        d["attempts"].append(a)
        self.assertEqual(audit(d)["searched_cells"], 1)

    def test_duplicate_cell_rejected(self):
        d = fixture()
        d["scope"].append(dict(d["scope"][0], id="s4", region=" jp "))
        with self.assertRaises(ValueError):
            audit(d)

    def test_no_evidence_rejected(self):
        d = fixture()
        d["attempts"][0]["urls"] = []
        with self.assertRaises(ValueError):
            audit(d)

    def test_blocked_origin_rejected(self):
        d = fixture()
        d["entities"][0]["attempt_ids"] = ["a2"]
        with self.assertRaises(ValueError):
            audit(d)

    def test_duplicate_entity_rejected(self):
        d = fixture()
        d["entities"].append(dict(d["entities"][0], id="e2"))
        with self.assertRaises(ValueError):
            audit(d)

    def test_listed_without_identity_rejected(self):
        d = fixture()
        d["entities"][0]["listing"] = "listed"
        with self.assertRaises(ValueError):
            audit(d)

    def test_future_search_rejected(self):
        d = fixture()
        d["attempts"][0]["date"] = "2026-01-02"
        with self.assertRaises(ValueError):
            audit(d)

    def test_empty_scope_rejected(self):
        d = fixture()
        d["scope"] = []
        with self.assertRaises(ValueError):
            audit(d)

    def test_excluded_retained_not_counted_as_candidate(self):
        d = fixture()
        d["entities"].append(dict(d["entities"][0], id="e2", identity="synthetic:2", decision="excluded"))
        r = audit(d)
        self.assertEqual(r["decisions"]["excluded"], 1)
        self.assertEqual(r["candidate_sectors"], {"water": 1})
