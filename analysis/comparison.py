"""Separate external, enterprise and price assessments without changing weights."""
from analysis.metrics import score

def breakdown(weights,ratings):
    groups={"external":("macro","industry"),"enterprise":("value_capture","technology","management","vision","financial"),"price":("valuation",)}
    score(weights,ratings)
    if set(weights)!=set(k for keys in groups.values() for k in keys):
        raise ValueError("unsupported evaluation axes")
    result={}
    for group,keys in groups.items():
        capacity=sum(weights[k] for k in keys)
        known=sum(weights[k] for k in keys if ratings[k] is not None)
        earned=sum(weights[k]*ratings[k]/5 for k in keys if ratings[k] is not None)
        result[group]={"capacity":capacity,"evaluated_weight":known,"earned":earned,"minimum":earned,"maximum":earned+capacity-known}
    return result
