"""Optional source-to-candidate trace, on top of the v1 discovery ledger."""
import argparse
import hashlib
import json
from pathlib import Path
from analysis.discovery import audit, require, string, rows, ids, url

PLAN_KEYS=("schema_version","research_id","as_of","question","method_commit","stop_rule","scope")
KINDS={"government","customer","supplier","consortium","technical","exchange","other"}
ROLES={"product","component","integrator","service","customer","research","other"}
STAGES={"concept","research","pilot","planned_contract","operating","product_offered","unknown"}
RELATIONS={"direct","parent_mapping","unknown"}

def plan_hash(record):
    plan={k:record[k] for k in PLAN_KEYS}
    audit(dict(plan,attempts=[],entities=[]))
    return hashlib.sha256(json.dumps(plan,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def trace(record,expected_plan_hash=None):
    result=audit(record)
    digest=plan_hash(record)
    if expected_plan_hash is not None:
        require(digest==expected_plan_hash,"planned scope changed")
    attempts={a["id"]:a for a in record["attempts"]}
    sources=ids(rows(record.get("inspected_sources"),"inspected sources"),"source")
    for s in sources.values():
        aid=s.get("attempt_id")
        require(isinstance(aid,str) and aid in attempts and attempts[aid]["state"]=="searched","source needs completed attempt")
        require(url(s.get("url")) and s["url"] in attempts[aid]["urls"],"source URL not in attempt")
        require(s.get("kind") in KINDS and string(s.get("locator")),"source kind and locator required")
    for a in attempts.values():
        if a["state"]=="searched":
            require(set(a["urls"])=={s["url"] for s in sources.values() if s["attempt_id"]==a["id"]},"inspected URL coverage mismatch")
    evidence=ids(rows(record.get("entity_evidence"),"entity evidence"),"entity evidence")
    entities={e["id"]:e for e in record["entities"]}
    for link in evidence.values():
        eid,sid=link.get("entity_id"),link.get("source_id")
        require(isinstance(eid,str) and eid in entities and isinstance(sid,str) and sid in sources,"unresolved entity evidence")
        require(sources[sid]["attempt_id"] in entities[eid]["attempt_ids"],"evidence outside entity search origin")
        require(link.get("role") in ROLES and link.get("stage") in STAGES and link.get("relation") in RELATIONS,"invalid evidence classification")
        require(all(string(link.get(k)) for k in ("named_subject","claim","limitation")),"missing evidence detail")
        if link["relation"]=="parent_mapping":
            mid=link.get("mapping_source_id")
            require(isinstance(mid,str) and mid in sources and sources[mid]["attempt_id"] in entities[eid]["attempt_ids"] and string(link.get("mapping_reason")),"parent mapping needs source and rationale")
    per_entity=[]
    for eid,e in entities.items():
        links=[l for l in evidence.values() if l["entity_id"]==eid]
        require(bool(links),"entity needs source-level evidence")
        if e["listing"]=="listed":
            require(any(s["url"]==e["listing_source"] and s["attempt_id"] in e["attempt_ids"] for s in sources.values()),"listing source not inspected")
        distinct={sources[l["source_id"]]["url"] for l in links}
        per_entity.append(dict(id=eid,evidence_count=len(links),distinct_evidence_urls=len(distinct),
            customer_document=any(sources[l["source_id"]]["kind"]=="customer" and l["relation"]!="unknown" for l in links),
            stages=sorted({l["stage"] for l in links}),roles=sorted({l["role"] for l in links}),
            unknown_relation=any(l["relation"]=="unknown" for l in links)))
    result.update(plan_sha256=digest,plan_hash_checked=expected_plan_hash is not None,
                  inspected_source_records=len(sources),entity_trace=per_entity,
                  limitations="Declared inspected sources and evidence links only; no independent timestamp, source truth, ownership verification, market recall or investment merit.")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("record",type=Path)
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--expected-plan-hash")
    a=p.parse_args()
    try:
        d=json.loads(a.record.read_text(encoding="utf-8"))
        out={"plan_sha256":plan_hash(d)} if a.plan_only else trace(d,a.expected_plan_hash)
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
