"""Offline JSON interface. No network, trading, or implicit unit conversion."""
import argparse
import json
from pathlib import Path
from analysis.metrics import finite
from analysis.engine import scenario, assess
from analysis.reverse import implied_growth
from analysis.evidence import validate

RUBRIC=Path(__file__).resolve().parents[1]/"methodology/rubric.json"
RISK_IDS={"liquidity","accounting","shareholder","technology","rights","regulation"}
MODELS={
    "scenario": (scenario, {"current_cap":"money","market":"money","share":"ratio","margin":"ratio","pe":"multiple","dilution":"ratio","years":"years"}),
    "reverse_dcf": (implied_growth, {"revenue":"money","margin":"ratio","years":"years","wacc":"ratio","terminal_growth":"ratio","cash":"money","debt":"money","target_equity":"money"})
}

def run(record):
    if not isinstance(record,dict) or record.get("schema_version")!=1:
        raise ValueError("unsupported record")
    if not isinstance(record.get("sources"),list) or not isinstance(record.get("claims"),list) or not all(isinstance(x,dict) for x in record["sources"]+record["claims"]):
        raise ValueError("invalid evidence collections")
    errors=validate(record)
    if errors:
        raise ValueError("; ".join(errors))
    claims={c["id"]:c for c in record["claims"]}
    def linked(refs):
        return isinstance(refs,list) and bool(refs) and all(isinstance(r,str) and r in claims and claims[r]["kind"]!="unknown" for r in refs)
    currency=record.get("currency")
    unit=record.get("money_unit")
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper() or unit not in ("units","thousands","millions","billions"):
        raise ValueError("invalid currency or money unit")
    rubric=json.loads(RUBRIC.read_text(encoding="utf-8"))
    if record.get("rubric_version")!=rubric["version"]:
        raise ValueError("rubric version mismatch")
    ratings=record.get("ratings")
    if not isinstance(ratings,dict) or set(ratings)!=set(rubric["weights"]):
        raise ValueError("rating keys mismatch")
    for key,r in ratings.items():
        if not isinstance(r,dict) or "value" not in r:
            raise ValueError("invalid rating")
        if r["value"] is not None and (not linked(r.get("claim_ids")) or r.get("confidence") not in ("low","medium","high") or not r.get("reason")):
            raise ValueError("rating lacks rationale or evidence: "+key)
    risks=record.get("risks")
    if not isinstance(risks,dict) or set(risks)!=RISK_IDS:
        raise ValueError("risk checklist incomplete")
    for r in risks.values():
        if not isinstance(r,dict) or r.get("state") not in ("clear","unresolved","confirmed") or not r.get("reason"):
            raise ValueError("invalid risk")
        if r["state"]!="unresolved" and not linked(r.get("claim_ids")):
            raise ValueError("risk evidence missing")
    assessment=assess(rubric["weights"],{k:r["value"] for k,r in ratings.items()},[r["state"] for r in risks.values()])
    outputs=[]
    models=record.get("models",[])
    if not isinstance(models,list):
        raise ValueError("models must be list")
    for model in models:
        if not isinstance(model,dict) or model.get("kind") not in MODELS:
            raise ValueError("unknown model")
        fn,spec=MODELS[model["kind"]]
        inputs=model.get("inputs")
        if not isinstance(inputs,dict) or set(inputs)!=set(spec):
            raise ValueError("model inputs mismatch")
        args={}
        for k,u in spec.items():
            item=inputs[k]
            if not isinstance(item,dict) or not finite(item.get("value")) or not linked(item.get("claim_ids")):
                raise ValueError("missing number or basis: "+k)
            expected=currency+":"+unit if u=="money" else u
            if item.get("unit")!=expected:
                raise ValueError("unit mismatch: "+k)
            args[k]=item["value"]
        outputs.append({"kind":model["kind"],"result":fn(**args)})
    return {"assessment":assessment,"models":outputs,"limitations":"Structural checks only; not verification of source truth or investment merit."}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("record",type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(run(json.loads(args.record.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        parser.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
