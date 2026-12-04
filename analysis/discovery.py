"""Offline search ledger: measures recorded effort, never market completeness."""
import argparse
import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROUTES = {"policy", "procurement", "capex", "standards", "customer", "patent", "literature", "listing", "other"}
STATES = {"searched", "blocked", "not_started"}
DECISIONS = {"candidate", "excluded", "deferred"}
LISTING = {"listed", "private", "acquired", "delisted", "unknown"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def string(x):
    return isinstance(x, str) and bool(x.strip())

def rows(x, label):
    require(isinstance(x, list) and all(isinstance(y, dict) for y in x), "invalid " + label)
    return x

def ids(items, label):
    result = {}
    for item in items:
        k = item.get("id")
        require(string(k) and k not in result, "invalid or duplicate " + label + " id")
        result[k] = item
    return result

def iso(x):
    require(string(x), "missing date")
    d = date.fromisoformat(x)
    require(d.isoformat() == x, "noncanonical date")
    return d

def url(x):
    if not string(x):
        return False
    u = urlsplit(x)
    return u.scheme in ("http", "https") and bool(u.hostname) and not u.username and not u.password

def audit(record):
    require(isinstance(record, dict) and type(record.get("schema_version")) is int and record["schema_version"] == 1, "unsupported schema")
    as_of = iso(record.get("as_of"))
    for k in ("research_id", "question", "stop_rule"):
        require(string(record.get(k)), "missing " + k)
    sha = record.get("method_commit")
    require(isinstance(sha, str) and len(sha) == 40 and all(c in "0123456789abcdef" for c in sha), "full commit required")
    scope = ids(rows(record.get("scope"), "scope"), "scope")
    require(bool(scope), "empty planned scope")
    cells = set()
    for item in scope.values():
        require(all(string(item.get(k)) for k in ("region", "sector", "route")), "invalid scope cell")
        require(item["route"] in ROUTES, "unknown route")
        cell = tuple(item[k].strip().casefold() for k in ("region", "sector", "route"))
        require(cell not in cells, "duplicate scope cell")
        cells.add(cell)
    attempts = ids(rows(record.get("attempts"), "attempts"), "attempt")
    touched = set()
    completed = set()
    blocked = set()
    for a in attempts.values():
        sid = a.get("scope_id")
        require(isinstance(sid, str) and sid in scope, "unknown scope")
        require(a.get("state") in STATES, "invalid search state")
        require(string(a.get("reason")), "missing search outcome")
        require(iso(a.get("date")) <= as_of, "future search")
        links = a.get("urls")
        require(isinstance(links, list) and all(url(u) for u in links), "invalid search URLs")
        if a["state"] != "not_started":
            require(string(a.get("query")) and string(a.get("language")), "missing query or language")
            touched.add(sid)
        if a["state"] == "searched":
            require(bool(links), "searched requires inspected URL")
            completed.add(sid)
        elif a["state"] == "blocked":
            blocked.add(sid)
    candidates = ids(rows(record.get("entities"), "entities"), "entity")
    identities = set()
    decisions = Counter()
    sectors = Counter()
    regions = Counter()
    listings = Counter()
    for e in candidates.values():
        for k in ("name", "identity", "reason", "counterevidence", "next_check"):
            require(string(e.get(k)), "missing entity " + k)
        key = e["identity"].strip().casefold()
        require(key not in identities, "duplicate entity identity")
        identities.add(key)
        require(e.get("decision") in DECISIONS and e.get("listing") in LISTING, "invalid entity state")
        require(string(e.get("region")) and string(e.get("sector")), "missing entity classification")
        refs = e.get("attempt_ids")
        require(isinstance(refs, list) and bool(refs) and all(isinstance(r, str) for r in refs), "missing attempt references")
        require(len(set(refs)) == len(refs) and all(r in attempts and attempts[r]["state"] == "searched" for r in refs), "invalid entity origin")
        require(type(e.get("previously_known")) is bool or e.get("previously_known") is None, "invalid familiarity")
        if e["listing"] == "listed":
            require(string(e.get("exchange")) and string(e.get("ticker")) and url(e.get("listing_source")), "listed identity requires source")
        decisions[e["decision"]] += 1
        if e["decision"] == "candidate":
            sectors[e["sector"]] += 1
            regions[e["region"]] += 1
            listings[e["listing"]] += 1
    by_route = {}
    for route in sorted({s["route"] for s in scope.values()}):
        planned = {k for k, s in scope.items() if s["route"] == route}
        by_route[route] = {"planned": len(planned), "searched": len(planned & completed)}
    selected = [e for e in candidates.values() if e["decision"] == "candidate"]
    return {
        "planned_cells": len(scope), "attempted_cells": len(touched),
        "searched_cells": len(completed), "searched_fraction": len(completed) / len(scope),
        "unsearched_cells": sorted(set(scope) - completed),
        "blocked_only_cells": sorted(blocked - completed),
        "by_route": by_route, "decisions": dict(decisions),
        "candidate_sectors": dict(sectors), "candidate_regions": dict(regions),
        "candidate_listing": dict(listings),
        "new_to_research": sum(e.get("previously_known") is False for e in selected),
        "familiarity_unknown": sum(e.get("previously_known") is None for e in selected),
        "input_sha256": hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()).hexdigest(),
        "limitations": "Recorded search effort only; no source truth, population recall, novelty to user, or investment merit verified."
    }

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(audit(json.loads(args.record.read_text(encoding="utf-8"))), ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError) as e:
        p.exit(2, str(e) + "\n")

if __name__ == "__main__":
    main()
