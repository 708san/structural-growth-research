"""Compare dated company guidance and actuals, without inferring management ability."""
from datetime import date
from analysis.metrics import finite

def compare(plan, actual):
    if not isinstance(plan,dict) or not isinstance(actual,dict):
        raise ValueError("invalid observations")
    for k in ("metric","unit","period_end","scope","basis"):
        if not isinstance(plan.get(k),str) or not plan[k].strip() or plan[k]!=actual.get(k):
            raise ValueError("incomparable "+k)
    try:
        published=date.fromisoformat(plan["published"])
        observed=date.fromisoformat(actual["published"])
        end=date.fromisoformat(plan["period_end"])
    except (KeyError,TypeError,ValueError):
        raise ValueError("invalid publication or period date") from None
    if not published<end<=observed:
        raise ValueError("plan/actual chronology mismatch")
    low,high,v=plan.get("low"),plan.get("high"),actual.get("value")
    if not all(finite(x) for x in (low,high,v)) or low>high:
        raise ValueError("invalid range or observation")
    mid=low/2+high/2
    return {"midpoint":mid,"actual":v,"range_status":"below" if v<low else "above" if v>high else "within",
            "deviation_from_midpoint":v-mid,"actual_to_midpoint":v/mid if mid>0 else None}
