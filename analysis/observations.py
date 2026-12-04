"""Typed numeric observations; structural provenance, not source verification."""
from datetime import date
from analysis.metrics import finite
from analysis.evidence import nonblank

KINDS={"actual","company_forecast","analyst_assumption"}
def validate_observations(items,claims,cutoff):
    if not isinstance(items,list):
        raise ValueError("observations must be list")
    result={}
    for x in items:
        if not isinstance(x,dict):
            raise ValueError("observation must be object")
        oid=x.get("id")
        if not nonblank(oid) or oid in result:
            raise ValueError("invalid or duplicate observation ID")
        if not all(nonblank(x.get(k)) for k in ("metric","entity","scope","unit","definition")) or not finite(x.get("value")):
            raise ValueError("invalid observation fields: "+oid)
        kind=x.get("kind")
        if kind not in KINDS:
            raise ValueError("invalid observation kind")
        start=date.fromisoformat(x["period_start"])
        end=date.fromisoformat(x["period_end"])
        if start>end or (kind=="actual" and end>cutoff):
            raise ValueError("invalid observation period")
        refs=x.get("claim_ids")
        if not isinstance(refs,list) or not refs or any(not isinstance(r,str) or r not in claims for r in refs):
            raise ValueError("missing observation basis")
        allowed={"actual":{"fact","third_party"},"company_forecast":{"company_claim"},"analyst_assumption":{"hypothesis","inference"}}[kind]
        if not any(claims[r]["kind"] in allowed for r in refs):
            raise ValueError("observation kind/basis mismatch")
        if any(claims[r]["kind"]=="unknown" for r in refs):
            raise ValueError("unknown observation basis")
        result[oid]=x
    return result

def decode_observation(item,expected_unit,observations,expected_metric,expected_entity):
    if not isinstance(item,dict) or set(item)!={"observation_id"}:
        raise ValueError("v2 requires observation reference only")
    oid=item["observation_id"]
    if not isinstance(oid,str) or oid not in observations:
        raise ValueError("unresolved observation")
    o=observations[oid]
    if o["unit"]!=expected_unit or o["metric"]!=expected_metric or o["entity"]!=expected_entity:
        raise ValueError("observation unit/metric/entity mismatch")
    return o
