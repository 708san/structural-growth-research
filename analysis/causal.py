"""Optional causal-path audit. No inferred causality, probabilities, or rating changes."""
import argparse
import json
import re
from pathlib import Path
from analysis.evidence import validate, nonblank

STAGES=("driver","need","adoption","capture","economics")
STATES={"supported","hypothesis","contested","unknown"}
DOCUMENTED={"fact","company_claim","third_party"}
ROLES={"base","alternative"}
SHA=re.compile(r"[0-9a-f]{40}\Z")

def require(ok,message):
    if not ok:
        raise ValueError(message)

def ids(values,claims):
    require(isinstance(values,list) and all(isinstance(x,str) and x in claims for x in values),"unresolved claim reference")
    require(len(values)==len(set(values)),"duplicate claim reference")
    return values

def audit(record):
    require(isinstance(record,dict) and type(record.get("schema_version")) is int and record["schema_version"]==1,"unsupported causal record")
    require(all(nonblank(record.get(k)) for k in ("entity","question","market_scope","method_commit")),"missing research context")
    require(SHA.fullmatch(record["method_commit"]) is not None,"full commit required")
    require(type(record.get("horizon_years")) is int and 5<=record["horizon_years"]<=15,"horizon must be 5-15 years")
    errors=validate(record)
    require(not errors,"; ".join(errors))
    claims={c["id"]:c for c in record["claims"]}
    paths=record.get("paths")
    require(isinstance(paths,list) and len(paths)>=2,"base and alternative paths required")
    seen=set()
    roles=[]
    results=[]
    for p in paths:
        require(isinstance(p,dict) and all(nonblank(p.get(k)) for k in ("id","name","mechanism_difference")),"missing path metadata")
        require(p["id"] not in seen,"duplicate path ID")
        seen.add(p["id"])
        require(p.get("role") in ROLES,"invalid path role")
        roles.append(p["role"])
        nodes=p.get("nodes")
        require(isinstance(nodes,list) and len(nodes)==len(STAGES),"five stage path required")
        require(all(isinstance(n,dict) and nonblank(n.get("statement")) for n in nodes),"invalid node")
        require(tuple(n.get("stage") for n in nodes)==STAGES,"stage order mismatch")
        links=p.get("links")
        require(isinstance(links,list) and len(links)==len(STAGES)-1,"one link per adjacent stage required")
        gaps=[]
        critical=[]
        for i,l in enumerate(links):
            require(isinstance(l,dict) and l.get("from")==STAGES[i] and l.get("to")==STAGES[i+1],"link order mismatch")
            require(all(nonblank(l.get(k)) for k in ("mechanism","necessary_condition","rival_explanation","falsifier","next_research")),"missing causal reasoning")
            require(l.get("state") in STATES and type(l.get("critical")) is bool,"invalid link status")
            support=ids(l.get("support"),claims)
            counter=ids(l.get("counter"),claims)
            require(not set(support)&set(counter),"claim used on both sides")
            require(not any(claims[x]["kind"]=="unknown" for x in support+counter),"unknown is not evidence")
            if l["state"]=="supported":
                require(any(claims[x]["kind"] in DOCUMENTED for x in support),"supported requires documented claim")
                require(not counter,"unresolved counterclaim: use contested or explain separate proposition")
            if l["state"]=="contested":
                require(bool(counter),"contested link requires counterclaim")
            missing=l.get("unknowns")
            require(isinstance(missing,list) and all(nonblank(x) for x in missing),"invalid unknowns")
            if l["state"]=="unknown":
                require(bool(missing),"unknown link needs explicit gap")
            if l["state"]!="supported" or missing:
                gap={"from":l["from"],"to":l["to"],"state":l["state"],"unknowns":missing,
                     "critical":l["critical"],"next_research":l["next_research"],"falsifier":l["falsifier"]}
                gaps.append(gap)
                if l["critical"]:
                    critical.append(gap)
        results.append({"id":p["id"],"name":p["name"],"role":p["role"],"gaps":gaps,"critical_gaps":critical,
                        "structural_status":"gaps_recorded" if gaps else "no_declared_gaps"})
    require(roles.count("base")==1 and "alternative" in roles,"exactly one base and at least one alternative required")
    base=next(p for p in paths if p["role"]=="base")
    signature=lambda p:tuple(n["statement"].strip() for n in p["nodes"])+tuple(l["mechanism"].strip() for l in p["links"])
    require(all(signature(p)!=signature(base) for p in paths if p["role"]=="alternative"),"alternative repeats base path")
    return {"entity":record["entity"],"horizon_years":record["horizon_years"],"path_count":len(results),
            "paths":results,"limitations":"Structural audit of analyst-declared links; no proof of causal truth, independent review, completeness, rating or valuation."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("record",type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(audit(json.loads(a.record.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
