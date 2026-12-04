"""Audit a frozen comparison plan against separately recorded outcomes."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from analysis.metrics import finite
from analysis.plan_actual import compare

IDENTITY=("entity","metric","unit","scope","basis","period_start","period_end")

def require(ok,message):
    if not ok:
        raise ValueError(message)

def nonblank(x):
    return isinstance(x,str) and bool(x.strip())

def day(x):
    require(nonblank(x),"missing date")
    d=date.fromisoformat(x)
    require(d.isoformat()==x,"noncanonical date")
    return d

def digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")).hexdigest()

def source(s):
    require(isinstance(s,dict) and all(nonblank(s.get(k)) for k in ("url","locator","published","accessed")),"missing source")
    u=urlsplit(s["url"])
    require(u.scheme in ("http","https") and bool(u.hostname) and not u.username and not u.password and not any(c.isspace() for c in s["url"]),"invalid source URL")
    p,a=day(s["published"]),day(s["accessed"])
    require(p<=a,"source chronology")
    return p,a

def identity(x):
    require(isinstance(x,dict) and all(nonblank(x.get(k)) for k in IDENTITY),"missing target identity")
    start,end=day(x["period_start"]),day(x["period_end"])
    require(start<=end,"invalid target period")
    return start,end

def index(items,label):
    require(isinstance(items,list) and bool(items),"empty "+label)
    out={}
    for item in items:
        require(isinstance(item,dict) and nonblank(item.get("id")) and item["id"] not in out,"duplicate or invalid "+label+" ID")
        out[item["id"]]=item
    return out

def validate_plan(plan):
    require(isinstance(plan,dict) and type(plan.get("schema_version")) is int and plan["schema_version"]==1,"unsupported plan")
    require(all(nonblank(plan.get(k)) for k in ("plan_id","selection_rule","population","method_commit","comparison_rule")),"missing plan fields")
    sha=plan["method_commit"]
    require(len(sha)==40 and all(c in "0123456789abcdef" for c in sha),"full commit required")
    cutoff,compiled=day(plan.get("cutoff")),day(plan.get("compiled_on"))
    mode=plan.get("mode")
    require(mode in ("retrospective","prospective_candidate"),"invalid mode")
    if mode=="prospective_candidate":
        require(compiled<=cutoff,"prospective plan compiled after cutoff")
    else:
        require(compiled>=cutoff,"retrospective compilation date")
    targets=index(plan.get("targets"),"target")
    seen=set()
    for t in targets.values():
        start,end=identity(t)
        key=tuple(t[k] for k in IDENTITY)
        require(key not in seen,"duplicate target identity")
        seen.add(key)
        f=t.get("forecast")
        require(isinstance(f,dict) and f.get("kind") in ("company_guidance","analyst_forecast"),"invalid forecast kind")
        p,a=source(f.get("source"))
        require(p<=cutoff and p<end and a<=compiled,"forecast outside cutoff or compilation")
        if mode=="prospective_candidate":
            require(end>cutoff and a<=cutoff,"prospective target not future or source accessed late")
        require(all(finite(f.get(k)) for k in ("low","high")) and f["low"]<=f["high"],"invalid forecast range")
        b=t.get("baseline")
        if b is not None:
            require(isinstance(b,dict) and all(b.get(k)==t[k] for k in IDENTITY[:5]),"baseline identity mismatch")
            bs,be=identity(b)
            bp,ba=source(b.get("source"))
            require(be<start and be<=bp<=cutoff and ba<=compiled,"baseline chronology")
            require(abs((end-start).days-(be-bs).days)<=7,"baseline duration mismatch")
            require(finite(b.get("value")),"invalid baseline")
        else:
            require(nonblank(t.get("baseline_missing_reason")),"missing baseline reason")
    return targets

def evaluate(plan,outcomes):
    targets=validate_plan(plan)
    require(isinstance(outcomes,dict) and type(outcomes.get("schema_version")) is int and outcomes["schema_version"]==1,"unsupported outcomes")
    require(outcomes.get("plan_id")==plan["plan_id"] and outcomes.get("plan_sha256")==digest(plan),"plan hash mismatch")
    cutoff,reviewed=day(plan["cutoff"]),day(outcomes.get("reviewed_on"))
    require(reviewed>=day(plan["compiled_on"]) and reviewed>cutoff,"invalid review date")
    actuals=index(outcomes.get("outcomes"),"outcome")
    require(set(actuals)==set(targets),"outcome IDs must preserve all targets")
    rows=[]
    for tid,t in targets.items():
        a=actuals[tid]
        require(all(a.get(k)==t[k] for k in IDENTITY),"actual identity mismatch")
        phase="ended_not_reported" if day(t["period_end"])<=cutoff else "future_period_end"
        r=dict(id=tid,entity=t["entity"],metric=t["metric"],unit=t["unit"],phase=phase,
               period_end=t["period_end"],forecast_kind=t["forecast"]["kind"])
        if a.get("status")=="missing":
            require(nonblank(a.get("reason")) and a.get("value") is None and a.get("source") is None,"missing outcome needs reason and no value")
            r.update(status="missing",reason=a["reason"])
        else:
            require(a.get("status")=="observed" and finite(a.get("value")),"invalid outcome")
            p,access=source(a.get("source"))
            require(p>cutoff and p>=day(t["period_end"]) and access<=reviewed,"actual chronology mismatch")
            f=t["forecast"]
            core={k:t[k] for k in ("metric","unit","period_end","scope","basis")}
            result=compare(dict(core,published=f["source"]["published"],low=f["low"],high=f["high"]),
                           dict(core,published=a["source"]["published"],value=a["value"]))
            error=abs(result["deviation_from_midpoint"])
            baseline=t.get("baseline")
            baseline_error=abs(a["value"]-baseline["value"]) if baseline is not None else None
            r.update(status="observed",**result,absolute_error=error,
                     absolute_relative_error=error/abs(a["value"]) if a["value"]!=0 else None,
                     baseline_value=baseline["value"] if baseline is not None else None,
                     baseline_absolute_error=baseline_error,
                     beats_baseline=error<baseline_error if baseline_error is not None else None)
            require(all(v is None or type(v) is bool or not isinstance(v,(int,float)) or finite(v) for v in r.values()),"nonfinite comparison")
        rows.append(r)
    observed=[r for r in rows if r["status"]=="observed"]
    paired=[r for r in observed if r["beats_baseline"] is not None]
    return {"plan_sha256":digest(plan),"mode":plan["mode"],"targets":len(rows),"observed":len(observed),
            "missing":len(rows)-len(observed),"paired_baseline":len(paired),
            "better_than_baseline":sum(r["beats_baseline"] for r in paired),
            "rows":rows,"limitations":"Hash detects changes relative to supplied digest, not independent timestamp or source truth. Retrospective selection, unequal horizons and company guidance do not prove agent predictive skill."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("outcomes",type=Path,nargs="?")
    args=p.parse_args()
    try:
        plan=json.loads(args.plan.read_text(encoding="utf-8"))
        if args.outcomes is None:
            validate_plan(plan)
            result={"plan_sha256":digest(plan),"mode":plan["mode"]}
        else:
            result=evaluate(plan,json.loads(args.outcomes.read_text(encoding="utf-8")))
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        p.exit(2,str(e)+"\n")
if __name__=="__main__":
    main()
