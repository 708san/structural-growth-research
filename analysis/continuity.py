"""Offline, append-only hypothesis revisions and monitoring queue.

The hash chain detects changes relative to a separately retained head. It is not
an independent timestamp, proof of source truth, or an investment decision.
"""
import argparse
import copy
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from analysis.evidence import validate, nonblank

AREAS={"numbers","macro","industry","technology","management","vision","valuation","counterevidence"}
STATES={"proposed","supported","weakened","rejected","undetermined"}
EVIDENCE={"fact","third_party","company_claim"}
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
SHA=re.compile(r"[0-9a-f]{40}\Z")
HASH=re.compile(r"[0-9a-f]{64}\Z")

def require(ok,message):
    if not ok:
        raise ValueError(message)

def day(x):
    require(nonblank(x),"missing date")
    d=date.fromisoformat(x)
    require(d.isoformat()==x,"noncanonical date")
    return d

def ident(x):
    return isinstance(x,str) and ID.fullmatch(x) is not None

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")).hexdigest()

def empty():
    return {"schema_version":1,"events":[]}

def references(items,claims):
    require(isinstance(items,list) and all(isinstance(x,str) and x in claims for x in items),"unknown claim reference")
    require(len(items)==len(set(items)),"duplicate claim reference")
    return items

def revision(p,previous):
    require(isinstance(p,dict),"invalid revision")
    fields={"hypothesis_id","entity","as_of","recorded_on","method_commit","thesis","state","reason",
            "sources","claims","support","counter","unknowns","monitors","next_research","affected_areas"}
    require(set(p)==fields,"revision fields mismatch")
    require(ident(p["hypothesis_id"]) and all(nonblank(p[k]) for k in ("entity","thesis","reason","next_research")),"missing hypothesis metadata")
    require(isinstance(p["method_commit"],str) and SHA.fullmatch(p["method_commit"]),"full method commit required")
    cutoff,recorded=day(p["as_of"]),day(p["recorded_on"])
    require(cutoff<=recorded,"information cutoff after recording")
    require(p["state"] in STATES,"invalid hypothesis state")
    errors=validate(p)
    require(not errors,"; ".join(errors))
    require(all(day(s["accessed"])<=recorded for s in p["sources"]),"source accessed after recording")
    claims={c["id"]:c for c in p["claims"]}
    support=references(p["support"],claims)
    counter=references(p["counter"],claims)
    require(not set(support)&set(counter),"same claim on both sides; separate the propositions")
    require(not any(claims[r]["kind"]=="unknown" for r in support+counter),"unknown is not support or counterevidence")
    if p["state"]=="supported":
        require(any(claims[r]["kind"] in EVIDENCE for r in support),"supported needs documented claim")
    if p["state"] in ("weakened","rejected"):
        require(any(claims[r]["kind"] in EVIDENCE for r in counter),"weakened/rejected needs documented counterclaim")
    unknowns=p["unknowns"]
    require(isinstance(unknowns,list) and all(nonblank(s) for s in unknowns),"invalid unknowns")
    areas=p["affected_areas"]
    require(isinstance(areas,list) and all(isinstance(a,str) and a in AREAS for a in areas) and len(areas)==len(set(areas)),"invalid affected areas")
    require(bool(areas),"affected review areas required")
    monitors=p["monitors"]
    require(isinstance(monitors,list),"invalid monitor list")
    indexed={}
    for m in monitors:
        require(isinstance(m,dict) and set(m)=={"id","condition","state","next_check","reason","claim_ids","areas"},"monitor fields mismatch")
        require(ident(m["id"]) and m["id"] not in indexed and nonblank(m["condition"]) and nonblank(m["reason"]),"invalid monitor")
        indexed[m["id"]]=m
        refs=references(m["claim_ids"],claims)
        require(isinstance(m["areas"],list) and bool(m["areas"]) and all(isinstance(a,str) and a in AREAS for a in m["areas"]) and len(m["areas"])==len(set(m["areas"])),"invalid monitor areas")
        if m["state"]=="open":
            day(m["next_check"])
        elif m["state"]=="closed":
            require(m["next_check"] is None and any(claims[r]["kind"] in EVIDENCE for r in refs),"closure requires documented basis and no next check")
        else:
            raise ValueError("invalid monitor state")
    if previous:
        require(p["entity"]==previous["entity"],"hypothesis entity changed")
        require(cutoff>=day(previous["as_of"]),"hypothesis cutoff moved backwards")
        old={m["id"]:m for m in previous["monitors"]}
        require(set(old)<=set(indexed),"monitor removed; close explicitly instead")
        for mid,prior in old.items():
            current=indexed[mid]
            require(prior["condition"]==current["condition"],"monitor condition changed; use new ID and close old")
            if prior["state"]!=current["state"] or prior["next_check"]!=current["next_check"]:
                require(current["reason"]!=prior["reason"],"monitor change requires updated reason")
        require(p["reason"]!=previous["reason"],"revision requires updated reason")
    return p

def audit(ledger,expected_head=None):
    require(isinstance(ledger,dict) and set(ledger)=={"schema_version","events"} and type(ledger["schema_version"]) is int and ledger["schema_version"]==1,"unsupported ledger")
    require(isinstance(ledger["events"],list),"invalid events")
    latest={}
    head=None
    last_date=None
    for i,e in enumerate(ledger["events"],1):
        require(isinstance(e,dict) and set(e)=={"seq","previous","payload","sha256"} and type(e["seq"]) is int and e["seq"]==i and e["previous"]==head,"broken chain")
        require(isinstance(e["sha256"],str) and HASH.fullmatch(e["sha256"]) and e["sha256"]==digest({k:v for k,v in e.items() if k!="sha256"}),"event hash mismatch")
        p=e["payload"]
        require(isinstance(p,dict) and ident(p.get("hypothesis_id")),"invalid hypothesis ID")
        hid=p["hypothesis_id"]
        revision(p,latest.get(hid))
        recorded=day(p["recorded_on"])
        require(last_date is None or recorded>=last_date,"recording chronology")
        latest[hid]=p
        head=e["sha256"]
        last_date=recorded
    if expected_head is not None:
        require(expected_head==head,"expected head mismatch")
    return latest,head,last_date

def append(ledger,payload,expected_head):
    latest,head,last_date=audit(ledger)
    require(expected_head==head,"expected head mismatch; reload ledger before appending")
    require(isinstance(payload,dict) and ident(payload.get("hypothesis_id")),"invalid hypothesis ID")
    revision(payload,latest.get(payload["hypothesis_id"]))
    require(last_date is None or day(payload["recorded_on"])>=last_date,"recording chronology")
    out=copy.deepcopy(ledger)
    event={"seq":len(out["events"])+1,"previous":head,"payload":copy.deepcopy(payload)}
    event["sha256"]=digest(event)
    out["events"].append(event)
    return out

def queue(ledger,as_of,expected_head=None):
    latest,head,last_date=audit(ledger,expected_head)
    today=day(as_of)
    require(last_date is None or today>=last_date,"queue date predates latest recording")
    due=[]
    future=[]
    summaries=[]
    for hid,p in sorted(latest.items()):
        summaries.append({"hypothesis_id":hid,"entity":p["entity"],"state":p["state"],"as_of":p["as_of"],
                          "method_commit":p["method_commit"],"thesis":p["thesis"],"reason":p["reason"],
                          "unknowns":p["unknowns"],"next_research":p["next_research"],"affected_areas":p["affected_areas"]})
        for m in p["monitors"]:
            if m["state"]!="open":
                continue
            item={"hypothesis_id":hid,"monitor_id":m["id"],"condition":m["condition"],"next_check":m["next_check"],
                  "areas":m["areas"],"reason":m["reason"]}
            (due if day(m["next_check"])<=today else future).append(item)
    key=lambda x:(x["next_check"],x["hypothesis_id"],x["monitor_id"])
    return {"head_sha256":head,"event_count":len(ledger["events"]),"hypothesis_count":len(latest),"as_of":as_of,
            "hypotheses":summaries,"due":sorted(due,key=key),"future":sorted(future,key=key),
            "limitations":"Date queue only; no live monitoring, evidence judgment, score changes, storage or independent timestamp guarantee."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("init")
    a=sub.add_parser("append")
    a.add_argument("ledger",type=Path)
    a.add_argument("revision",type=Path)
    a.add_argument("--expected-head",required=True,help="Previous SHA-256 or EMPTY")
    q=sub.add_parser("queue")
    q.add_argument("ledger",type=Path)
    q.add_argument("--as-of",required=True)
    q.add_argument("--expected-head")
    args=parser.parse_args()
    try:
        if args.command=="init":
            result=empty()
        else:
            ledger=json.loads(args.ledger.read_text(encoding="utf-8"))
            if args.command=="append":
                result=append(ledger,json.loads(args.revision.read_text(encoding="utf-8")),None if args.expected_head=="EMPTY" else args.expected_head)
            else:
                result=queue(ledger,args.as_of,args.expected_head)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        parser.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
