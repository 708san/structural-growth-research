"""Structural research completion gate; does not judge truth."""
from analysis.evidence import nonblank
REQUIRED=("numbers","macro","industry","technology","management","vision","valuation","counterevidence")
def review_status(review, claims):
    if review is None:
        return {"status":"not_reviewed","missing":list(REQUIRED)}
    if not isinstance(review,dict) or set(review)!=set(REQUIRED):
        raise ValueError("review checklist incomplete")
    missing=[]
    failed=[]
    for key,item in review.items():
        if not isinstance(item,dict) or item.get("state") not in ("pass","fail","not_reviewed") or not nonblank(item.get("reason")):
            raise ValueError("invalid review item")
        state=item["state"]
        refs=item.get("claim_ids",[])
        if not isinstance(refs,list) or any(not isinstance(r,str) or r not in claims for r in refs):
            raise ValueError("invalid review references")
        if state=="pass" and not any(claims[r]["kind"] in ("fact","company_claim","third_party") for r in refs):
            raise ValueError("review pass requires documented claim")
        if state=="fail":
            failed.append(key)
        if state=="not_reviewed":
            missing.append(key)
    return {"status":"failed" if failed else "incomplete" if missing else "self_reviewed","missing":missing,"failed":failed}
