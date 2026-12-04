"""Annual external-only segment aggregation. Not GAAP consolidation."""
import re
from math import fsum
from analysis.metrics import finite

SEGMENT_FIELDS={k:"money" for k in ("revenue","cash_operating_cost","capex","working_capital_increase")}
COMMON_FIELDS={k:"money" for k in ("corporate_cash_cost","corporate_capex","corporate_working_capital_increase")}
OPERATING_FIELDS=("revenue","cash_operating_contribution","capex","working_capital_increase")
BASIS="external_only_unallocated_corporate"
ID=re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")

def require(ok,message):
    if not ok:
        raise ValueError(message)

def segment_id(value):
    return isinstance(value,str) and ID.fullmatch(value) is not None

def validate_rows(rows,spec,signed):
    require(isinstance(rows,list) and 1<=len(rows)<=50,"invalid annual horizon")
    for r in rows:
        require(isinstance(r,dict) and set(r)==set(spec),"annual inputs mismatch")
        require(all(finite(v) and (k in signed or v>=0) for k,v in r.items()),"invalid annual amount")

def safe_sum(values):
    try:
        n=fsum(values)
    except OverflowError as e:
        raise ValueError("nonfinite sum") from e
    require(finite(n),"nonfinite sum")
    return n

def operating_row(i,revenue,contribution,capex,wc):
    require(all(finite(v) for v in (revenue,contribution,capex,wc)) and min(revenue,capex)>=0,"invalid operating amount")
    proxy=safe_sum((contribution,-capex,-wc))
    margin=contribution/revenue if revenue else None
    require(margin is None or finite(margin),"nonfinite margin")
    return dict(year=i,revenue=revenue,cash_operating_contribution=contribution,
                capex=capex,working_capital_increase=wc,cash_operating_margin=margin,
                pre_tax_pre_financing_cash_proxy=proxy)

def segment_projection(years):
    validate_rows(years,SEGMENT_FIELDS,{"working_capital_increase"})
    return {"years":[operating_row(i,r["revenue"],r["revenue"]-r["cash_operating_cost"],
                                    r["capex"],r["working_capital_increase"])
                     for i,r in enumerate(years,1)],
            "limitations":"Direct assumed external revenue and cash cost; no endogenous demand, price, or market share."}

def consolidate(segments,expected_segment_ids,years):
    """segments: mapping of disjoint external-only segment IDs to annual operating rows."""
    require(isinstance(expected_segment_ids,list) and len(expected_segment_ids)>=2
            and all(segment_id(s) for s in expected_segment_ids)
            and len(set(expected_segment_ids))==len(expected_segment_ids),"at least two distinct segment IDs required")
    require(isinstance(segments,dict) and set(segments)==set(expected_segment_ids),"segment coverage mismatch")
    validate_rows(years,COMMON_FIELDS,{"corporate_working_capital_increase"})
    for rows in segments.values():
        require(isinstance(rows,list) and len(rows)==len(years),"segment horizon mismatch")
        for i,r in enumerate(rows,1):
            require(isinstance(r,dict) and type(r.get("year")) is int and r["year"]==i
                    and all(k in r and finite(r[k]) for k in OPERATING_FIELDS),"invalid operating row")
            require(r["revenue"]>=0 and r["capex"]>=0,"negative revenue or capex")
    out=[]
    for i,common in enumerate(years):
        parts={s:{k:segments[s][i][k] for k in OPERATING_FIELDS} for s in expected_segment_ids}
        revenue=safe_sum(p["revenue"] for p in parts.values())
        before=safe_sum(p["cash_operating_contribution"] for p in parts.values())
        contribution=safe_sum((before,-common["corporate_cash_cost"]))
        capex=safe_sum([p["capex"] for p in parts.values()]+[common["corporate_capex"]])
        wc=safe_sum([p["working_capital_increase"] for p in parts.values()]+[common["corporate_working_capital_increase"]])
        row=operating_row(i+1,revenue,contribution,capex,wc)
        for p in parts.values():
            p["revenue_share"]=p["revenue"]/revenue if revenue else None
        row.update(segments=parts,segment_contribution_before_corporate=before,**common)
        out.append(row)
    return {"years":out,"segment_ids":list(expected_segment_ids),"basis":BASIS,
            "limitations":"Declared disjoint external-only operating scopes; shared costs excluded from segments. Not GAAP consolidation, no intercompany eliminations, segment tax, cross-subsidy constraints, or proof of coverage."}
