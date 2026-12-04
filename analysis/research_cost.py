"""Reconcile disclosed R&D expense before explicitly identified offsets, not R&D cash or value."""
import argparse
import json
from datetime import date
from pathlib import Path
from analysis.evidence import validate, nonblank
from analysis.observations import validate_observations, decode_observation
from analysis.metrics import finite

FIELDS=("revenue","rd_net_expense","rd_expense_offset","rd_share_based_compensation")

def reconcile(revenue,rd_net_expense,rd_expense_offset,rd_share_based_compensation):
    values=(revenue,rd_net_expense,rd_expense_offset,rd_share_based_compensation)
    if not all(finite(v) for v in values) or min(revenue,rd_expense_offset,rd_share_based_compensation)<0:
        raise ValueError("invalid amounts")
    before_offset=rd_net_expense+rd_expense_offset
    if not finite(before_offset) or before_offset<0 or rd_share_based_compensation>before_offset:
        raise ValueError("inconsistent disclosed expense components")
    ratios={"net_expense_to_revenue":rd_net_expense/revenue if revenue else None,
            "expense_before_offset_to_revenue":before_offset/revenue if revenue else None,
            "share_compensation_fraction_before_offset":rd_share_based_compensation/before_offset if before_offset else None}
    if not all(v is None or finite(v) for v in ratios.values()):
        raise ValueError("nonfinite ratio")
    return dict(revenue=revenue,rd_net_expense=rd_net_expense,rd_expense_offset=rd_expense_offset,
                rd_expense_before_identified_offset=before_offset,
                rd_share_based_compensation=rd_share_based_compensation,**ratios)

def audit(record):
    if not isinstance(record,dict) or type(record.get("schema_version")) is not int or record["schema_version"]!=2:
        raise ValueError("strict v2 required")
    errors=validate(record)
    if errors:
        raise ValueError("; ".join(errors))
    entity=record.get("entity")
    currency=record.get("currency")
    scale=record.get("money_unit")
    if not nonblank(entity) or not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper() or scale not in ("units","thousands","millions","billions"):
        raise ValueError("invalid entity or money unit")
    if record.get("rd_basis")!="net_expense_plus_identified_recognized_offsets":
        raise ValueError("explicit net expense and offset basis required")
    cutoff=date.fromisoformat(record["as_of"])
    observations=validate_observations(record.get("observations"),{c["id"]:c for c in record["claims"]},cutoff)
    rows=record.get("rd_periods")
    if not isinstance(rows,list) or not rows:
        raise ValueError("annual periods required")
    output=[]
    previous=None
    unit=currency+":"+scale
    definitions=None
    for row in rows:
        if not isinstance(row,dict) or set(row)!=set(FIELDS):
            raise ValueError("explicit four observation references required")
        obs={k:decode_observation(row[k],unit,observations,k,entity) for k in FIELDS}
        if any(v["kind"]!="actual" or v["scope"]!="consolidated" for v in obs.values()):
            raise ValueError("consolidated actual expense and revenue required")
        periods={(v["period_start"],v["period_end"]) for v in obs.values()}
        if len(periods)!=1:
            raise ValueError("mismatched annual period")
        start,end=next(iter(periods))
        s,e=date.fromisoformat(start),date.fromisoformat(end)
        if not 364<=(e-s).days+1<=371 or previous is not None and s<=previous:
            raise ValueError("annual periods must be ordered and nonoverlapping")
        previous=e
        defs={k:v["definition"] for k,v in obs.items()}
        if definitions is not None and defs!=definitions:
            raise ValueError("changed definition; compare separately")
        definitions=defs
        values=reconcile(**{k:v["value"] for k,v in obs.items()})
        output.append(dict(period_start=start,period_end=end,days=(e-s).days+1,
                           observation_ids={k:v["id"] for k,v in obs.items()},**values))
    return dict(entity=entity,as_of=record["as_of"],money_unit=unit,periods=output,
                limitations="Adds only identified recognized offsets. Not cash spending, total innovation investment, R&D productivity, return on investment or proof of patent value. Includes other noncash items; verify accounting scope and capitalized costs separately.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("record",type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(audit(json.loads(a.record.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,OSError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
