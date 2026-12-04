"""Research readiness and paired quality-review bookkeeping, not merit scoring."""
import argparse
import hashlib
import json
from pathlib import Path
from analysis.run import run
from analysis.intake import prepare
from analysis.evidence import nonblank
from analysis.metrics import finite
from analysis.review import REQUIRED

def require(ok,message):
    if not ok:
        raise ValueError(message)

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def readiness(record):
    """Report distinct dimensions. Do not modify the rating or risk gate."""
    result=run(record)
    unknown=[k for k,v in record["ratings"].items() if v["value"] is None]
    risks={s:[k for k,v in record["risks"].items() if v["state"]==s]
           for s in ("clear","unresolved","confirmed")}
    rev=result["review"]
    return {"entity":record.get("entity"),"as_of":record["as_of"],
            "input_sha256":result["input_sha256"],
            "observations":len(record.get("observations",[])),
            "rating_axes_evaluated":len(record["ratings"])-len(unknown),
            "rating_axes_total":len(record["ratings"]),"unrated_axes":unknown,
            "risk_states":risks,"review_status":rev["status"],
            "review_missing":rev.get("missing",[]),"review_failed":rev.get("failed",[]),
            "model_count":len(result["models"]),"risk_gate":result["assessment"]["gate"],
            "limitations":"Counts and declared review state only. No proof of evidence truth, research completeness, or independent validation."}

def pilot_readiness(root):
    """Only the three preselected public numerical regression fixtures."""
    rows=[]
    for stem in ("fluence-fy25","mobileye-9m25","nvidia-q3fy26"):
        d,b=(json.loads((Path(root)/f"{stem}-{part}.json").read_text(encoding="utf-8"))
             for part in ("draft","intake"))
        p=prepare(d,b)
        rows.append(dict(readiness(p["record"]),intake_missing=p["missing"]))
    return {"cases":rows,"observation_count":sum(r["observations"] for r in rows),
            "intake_missing":sum(r["intake_missing"] for r in rows),
            "ratings_evaluated":sum(r["rating_axes_evaluated"] for r in rows),
            "ratings_total":sum(r["rating_axes_total"] for r in rows),
            "risk_unresolved":sum(len(r["risk_states"]["unresolved"]) for r in rows),
            "risk_total":sum(sum(len(v) for v in r["risk_states"].values()) for r in rows),
            "model_count":sum(r["model_count"] for r in rows),
            "limitations":"Numerical regression fixture inspection, not a completed company study or a baseline comparison."}

DIMENSIONS=("evidence","calculation","coverage","counterevidence")
STATES=("pass","fail","omitted","unverified")

def indexed(items,label):
    require(isinstance(items,list) and bool(items),"empty "+label)
    out={}
    for item in items:
        require(isinstance(item,dict) and nonblank(item.get("id")) and item["id"] not in out,"invalid or duplicate "+label)
        out[item["id"]]=item
    return out

def validate_plan(plan):
    require(isinstance(plan,dict) and type(plan.get("schema_version")) is int and plan["schema_version"]==1,"unsupported comparison plan")
    for k in ("id","question","as_of","source_policy","model_policy","time_policy","method_commit","review_policy"):
        require(nonblank(plan.get(k)),"missing "+k)
    from datetime import date
    date.fromisoformat(plan["as_of"])
    sha=plan["method_commit"]
    require(len(sha)==40 and all(c in "0123456789abcdef" for c in sha),"full method commit required")
    require(type(plan.get("budget_seconds")) is int and plan["budget_seconds"]>0,"invalid time budget")
    tasks=indexed(plan.get("tasks"),"task")
    for task in tasks.values():
        require(nonblank(task.get("entity")) and nonblank(task.get("question")),"missing task")
        checks=indexed(task.get("checks"),"check")
        require(all(c.get("dimension") in DIMENSIONS and nonblank(c.get("criterion")) for c in checks.values()),"invalid criterion")
        require(set(c["dimension"] for c in checks.values())==set(DIMENSIONS),"missing comparison dimension")
    return tasks

def compare_reviews(plan,review):
    tasks=validate_plan(plan)
    require(isinstance(review,dict) and type(review.get("schema_version")) is int and review["schema_version"]==1,"unsupported review")
    require(review.get("plan_sha256")==fingerprint(plan),"plan hash mismatch")
    require(nonblank(review.get("reviewer")) and review.get("review_mode") in ("self","separate_reviewer"),"reviewer required")
    require(type(review.get("blinded")) is bool,"declare blinding status")
    entries=indexed(review.get("tasks"),"review task")
    require(set(entries)==set(tasks),"missing or extra task")
    results=[]
    sessions=set()
    artifacts=set()
    for tid,task in tasks.items():
        entry=entries[tid]
        arms=entry.get("arms")
        require(isinstance(arms,dict) and set(arms)=={"A","B"},"two anonymous arms required")
        checks=indexed(task["checks"],"check")
        statuses={}
        for label,arm in arms.items():
            require(isinstance(arm,dict),"invalid arm")
            require(arm.get("status") in ("completed","not_run","blocked"),"invalid arm status")
            if arm["status"]!="completed":
                require(nonblank(arm.get("reason")) and arm.get("checks") is None and arm.get("elapsed_seconds") is None and arm.get("session_id") is None and arm.get("artifact_sha256") is None,"unrun arm requires reason, not scores")
                statuses[label]={"status":arm["status"],"reason":arm["reason"]}
                continue
            sid=arm.get("session_id")
            sha=arm.get("artifact_sha256")
            require(nonblank(sid) and sid not in sessions,"distinct sessions required")
            require(isinstance(sha,str) and len(sha)==64 and all(c in "0123456789abcdef" for c in sha),"artifact hash required")
            require(sha not in artifacts,"duplicate submitted artifact")
            sessions.add(sid)
            artifacts.add(sha)
            elapsed=arm.get("elapsed_seconds")
            require(finite(elapsed) and elapsed>=0,"invalid elapsed time")
            require(type(arm.get("conditions_match")) is bool and nonblank(arm.get("conditions_note")),"condition comparison required")
            scores=indexed(arm.get("checks"),"check review")
            require(set(scores)==set(checks),"all preregistered checks required")
            for cid,c in scores.items():
                require(c.get("state") in STATES and nonblank(c.get("reason")),"invalid adjudication")
                if c["state"] in ("pass","fail"):
                    require(nonblank(c.get("evidence_locator")),"review evidence required")
            by_dimension={d:{s:sum(checks[k]["dimension"]==d and c["state"]==s for k,c in scores.items()) for s in STATES} for d in DIMENSIONS}
            statuses[label]={"status":"completed","elapsed_seconds":elapsed,
                             "within_budget":elapsed<=plan["budget_seconds"],
                             "conditions_match":arm["conditions_match"],
                             "counts":by_dimension}
        comparable=all(s["status"]=="completed" and s["within_budget"] and s["conditions_match"] for s in statuses.values())
        results.append({"id":tid,"arms":statuses,"paired_conditions_met":comparable})
    return {"plan_sha256":fingerprint(plan),"review_mode":review["review_mode"],"blinded_declared":review["blinded"],
            "tasks":results,"paired_tasks":sum(r["paired_conditions_met"] for r in results),
            "planned_tasks":len(tasks),"limitations":"Self-reported execution conditions, review judgments and blinding. No automatic winner, independent-review certification, or investment-performance inference."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("readiness")
    a.add_argument("record",type=Path)
    a=sub.add_parser("pilot")
    a.add_argument("data",type=Path)
    a=sub.add_parser("compare")
    a.add_argument("plan",type=Path)
    a.add_argument("review",type=Path,nargs="?")
    args=p.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))
    try:
        if args.command=="readiness":
            out=readiness(read(args.record))
        elif args.command=="pilot":
            out=pilot_readiness(args.data)
        elif args.review is None:
            plan=read(args.plan)
            validate_plan(plan)
            out={"plan_sha256":fingerprint(plan),"tasks":len(plan["tasks"])}
        else:
            out=compare_reviews(read(args.plan),read(args.review))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
