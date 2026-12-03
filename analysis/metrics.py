"""Deterministic research helpers; amounts must share currency/unit."""
import math

def finite(x):
    return type(x) in (int,float) and math.isfinite(x)

def score(weights, ratings):
    if set(weights)!=set(ratings) or any(not finite(w) or w<=0 for w in weights.values()) or sum(weights.values())!=100:
        raise ValueError("invalid rubric or keys")
    known=0
    total=0
    for key,w in weights.items():
        r=ratings[key]
        if r is None:
            continue
        if not finite(r) or not 0<=r<=5:
            raise ValueError("invalid rating")
        known+=w
        total+=w*r/5
    return {"earned":total,"evaluated_weight":known,"minimum":total,"maximum":total+100-known}

def target_profit(market_cap, multiple, pe, dilution=0):
    if not all(finite(x) for x in (market_cap,multiple,pe,dilution)) or min(market_cap,multiple,pe)<=0 or dilution<0:
        raise ValueError("invalid valuation inputs")
    return market_cap*multiple*(1+dilution)/pe

def share_multiple(current_cap, future_cap, dilution=0):
    if not all(finite(x) for x in (current_cap,future_cap,dilution)) or current_cap<=0 or future_cap<0 or dilution<0:
        raise ValueError("invalid valuation inputs")
    return future_cap/current_cap/(1+dilution)
