"""Explicit unit normalization and evidence-linked observation intake (offline)."""
import argparse
import copy
import json
import re
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path
from analysis.evidence import validate, nonblank
from analysis.observations import validate_observations
from analysis.metrics import finite

SCALES={"units":0,"thousands":3,"millions":6,"billions":9}
NUM=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)\Z")
RATIO={"percent":("ratio",-2),"ratio":("ratio",0),
       "signed_percent":("signed_ratio",-2),"signed_ratio":("signed_ratio",0)}

def require(ok,message):
    if not ok:
        raise ValueError(message)

def parse(raw):
    require(isinstance(raw,str) and len(raw)<=100 and NUM.fullmatch(raw) is not None,
            "raw_value must be a plain decimal string")
    return Decimal(raw)

def unit_spec(unit):
    require(nonblank(unit),"unit required")
    if unit in RATIO:
        return RATIO[unit]
    parts=unit.split(":")
    if len(parts)==2 and parts[1] in SCALES:
        prefix,scale=parts
        require(prefix=="shares" or (len(prefix)==3 and prefix.isascii() and prefix.isalpha() and prefix.isupper()),"invalid currency")
        return prefix,SCALES[scale]
    # Other model units are explicit identity conversions only.
    if unit in ("multiple","years") or re.fullmatch(r"[A-Z]{3}/share",unit) or re.fullmatch(r"quantity:[^:/\s]+",unit) or re.fullmatch(r"[A-Z]{3}:(?:units|thousands|millions|billions)/quantity:[^:/\s]+",unit):
        return unit,0
    raise ValueError("unsupported unit: "+unit)

def normalize(raw,source_unit,target_unit):
    x=parse(raw)
    family,power=unit_spec(source_unit)
    target_family,target_power=unit_spec(target_unit)
    require(family==target_family,"incompatible units or currencies")
    require(target_unit not in ("percent","signed_percent"),"target ratio must be fractional")
    with localcontext() as ctx:
        ctx.prec=120
        y=x.scaleb(power-target_power)
    if family=="ratio":
        require(0<=y<=1,"unsigned ratio outside [0,1]")
    if y==y.to_integral_value():
        value=int(y)
    else:
        value=float(y)
        require(finite(value) and Decimal(str(value))==y,"numeric precision loss")
    require(finite(value),"nonfinite value")
    return value,format(y,"f")

def prepare(record,batch):
    require(isinstance(record,dict) and type(record.get("schema_version")) is int and record["schema_version"]==2,"v2 draft required")
    require(isinstance(batch,dict) and type(batch.get("schema_version")) is int and batch["schema_version"]==1,"unsupported intake")
    result=copy.deepcopy(record)
    errors=validate(result)
    require(not errors,"; ".join(errors))
    entity=result.get("entity")
    require(nonblank(entity),"entity required")
    cutoff=date.fromisoformat(result["as_of"])
    claims={c["id"]:c for c in result["claims"]}
    old=validate_observations(result.get("observations"),claims,cutoff)
    defaults=batch.get("defaults",{})
    allowed={"entity","scope","definition","kind","period_start","period_end","claim_ids","raw_unit","unit"}
    require(isinstance(defaults,dict) and set(defaults)<=allowed,"invalid intake defaults")
    rows=batch.get("rows")
    require(isinstance(rows,list) and bool(rows),"empty intake")
    audit=[]
    seen=set(old)
    required={"id","metric","entity","scope","definition","kind","period_start","period_end","claim_ids","raw_unit","unit","raw_value"}
    for row in rows:
        require(isinstance(row,dict) and set(row)<=required|{"missing_reason"},"invalid intake row")
        r={**defaults,**row}
        oid=r.get("id")
        require(nonblank(oid) and oid not in seen,"invalid or duplicate observation ID")
        seen.add(oid)
        require(r.get("entity")==entity,"entity mismatch")
        require(all(nonblank(r.get(k)) for k in ("metric","scope","definition","kind","period_start","period_end","unit")),"missing intake metadata")
        # Check all period/kind/reference metadata, even for missing values.
        stub={k:r[k] for k in ("id","metric","entity","scope","definition","kind","period_start","period_end","unit")}
        stub["claim_ids"]=r.get("claim_ids")
        if r.get("raw_value") is None:
            require("raw_value" in r and nonblank(r.get("missing_reason")),"missing value needs explicit reason")
            # Unknown values are not observations; allow no claims but check any supplied refs.
            refs=stub["claim_ids"]
            require(isinstance(refs,list) and all(isinstance(v,str) and v in claims for v in refs),"invalid missing references")
            start,end=date.fromisoformat(stub["period_start"]),date.fromisoformat(stub["period_end"])
            require(stub["kind"] in ("actual","company_forecast","analyst_assumption") and start<=end and (stub["kind"]!="actual" or end<=cutoff),"invalid missing period or kind")
            unit_spec(stub["unit"])
            audit.append(dict(stub,status="missing",reason=r["missing_reason"]))
            continue
        require(set(r)>=required and "missing_reason" not in r,"incomplete numeric row")
        value,decimal=normalize(r["raw_value"],r["raw_unit"],r["unit"])
        stub["value"]=value
        stub["intake_provenance"]={"raw_value":r["raw_value"],"raw_unit":r["raw_unit"],"normalized_decimal":decimal}
        result["observations"].append(stub)
        audit.append(dict(id=oid,status="normalized",**stub["intake_provenance"],unit=r["unit"]))
    validate_observations(result["observations"],claims,cutoff)
    return {"record":result,"audit":audit,"normalized":sum(r["status"]=="normalized" for r in audit),
            "missing":sum(r["status"]=="missing" for r in audit),
            "limitations":"Draft conversion only. Run analysis.run separately; original source and accounting meaning require review."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("record",type=Path)
    p.add_argument("batch",type=Path)
    args=p.parse_args()
    try:
        result=prepare(json.loads(args.record.read_text(encoding="utf-8")),json.loads(args.batch.read_text(encoding="utf-8")))
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
