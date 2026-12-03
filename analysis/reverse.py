"""Reverse valuation: constant revenue growth, fixed normalized FCFF margin."""
from analysis.engine import dcf, _numbers

def implied_growth(revenue, margin, years, wacc, terminal_growth, cash, debt, target_equity, low=-.9, high=3.0):
    _numbers(revenue,margin,wacc,terminal_growth,cash,debt,target_equity,low,high)
    if type(years) is not int or not 1<=years<=50 or revenue<=0 or not 0<margin<=1 or target_equity<=0 or not -1<low<high:
        raise ValueError("invalid reverse model")
    def value(g):
        return dcf([revenue*(1+g)**i*margin for i in range(1,years+1)],wacc,terminal_growth,cash,debt)["equity_value"]
    lo,hi=low,high
    if not value(lo)<=target_equity<=value(hi):
        return {"status":"outside_bounds","bounds":[low,high],"equity_bounds":[value(lo),value(hi)]}
    for _ in range(100):
        mid=(lo+hi)/2
        if value(mid)<target_equity:
            lo=mid
        else:
            hi=mid
    g=(lo+hi)/2
    return {"status":"solved","implied_growth":g,"terminal_revenue":revenue*(1+g)**years,"equity_value":value(g)}
