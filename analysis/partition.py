"""Reconcile explicitly declared, non-overlapping revenue classifications.

Only checks declared scope structure and numerical consistency. It cannot verify
whether an issuer's classification is economically exhaustive or non-overlapping.
"""
from datetime import date
from decimal import Decimal
from analysis.evidence import validate
from analysis.observations import validate_observations

def reconcile(record, parent_id, child_ids, dimension):
    errors=validate(record)
    if errors:
        raise ValueError("; ".join(errors))
    if type(record.get("schema_version")) is not int or record["schema_version"]!=2:
        raise ValueError("strict v2 required")
    claims={c["id"]:c for c in record["claims"]}
    obs=validate_observations(record["observations"],claims,date.fromisoformat(record["as_of"]))
    if not isinstance(dimension,str) or not dimension or any(c in dimension for c in ":/") or dimension.strip()!=dimension:
        raise ValueError("invalid classification dimension")
    if not isinstance(child_ids,list) or not child_ids or any(not isinstance(x,str) for x in child_ids) or len(set(child_ids))!=len(child_ids) or parent_id in child_ids:
        raise ValueError("invalid child IDs")
    if parent_id not in obs or any(x not in obs for x in child_ids):
        raise ValueError("unresolved observation")
    parent=obs[parent_id]
    if parent["metric"]!="revenue" or parent["kind"]!="actual" or parent["entity"]!=record.get("entity"):
        raise ValueError("actual revenue of record entity required")
    fields=("metric","entity","unit","kind","period_start","period_end","definition")
    scope=parent["scope"]
    if scope=="consolidated":
        prefix=dimension+":"
    elif scope.startswith(dimension+":"):
        prefix=scope+"/"
    else:
        raise ValueError("parent classification mismatch")
    seen=set()
    children=[]
    for oid in child_ids:
        c=obs[oid]
        if any(c[k]!=parent[k] for k in fields):
            raise ValueError("incompatible observation")
        s=c["scope"]
        if not s.startswith(prefix) or not s[len(prefix):] or "/" in s[len(prefix):] or ":" in s[len(prefix):] or s in seen:
            raise ValueError("mixed, duplicate or non-immediate classification")
        seen.add(s)
        children.append(Decimal(str(c["value"])))
    total=Decimal(str(parent["value"]))
    if total<0 or any(x<0 for x in children):
        raise ValueError("nonnegative revenue required")
    subtotal=sum(children,Decimal(0))
    difference=total-subtotal
    return {"dimension":dimension,"parent_id":parent_id,"child_ids":list(child_ids),
            "unit":parent["unit"],"parent":str(total),"subtotal":str(subtotal),
            "difference":str(difference),
            "status":"equal" if difference==0 else "below_parent" if difference>0 else "above_parent",
            "limitations":"Exact arithmetic of displayed amounts; classification and rounding require semantic review. Not a market share or proof of completeness."}
