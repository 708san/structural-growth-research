"""Pure deterministic models; inputs must share units and currency."""
from analysis.metrics import finite, score, share_multiple

def _numbers(*xs):
    if not all(finite(x) for x in xs):
        raise ValueError("non-finite or non-numeric input")

def cagr(start,end,years):
    _numbers(start,end,years)
    if start<=0 or end<0 or years<=0:
        raise ValueError("invalid growth domain")
    return (end/start)**(1/years)-1

def roic(nopat,average_capital):
    _numbers(nopat,average_capital)
    if average_capital<=0:
        raise ValueError("capital must be positive")
    return nopat/average_capital

def free_cash_flow(operating_cf,capex):
    _numbers(operating_cf,capex)
    if capex<0:
        raise ValueError("capex must be positive expenditure")
    return operating_cf-capex

def runway(cash,monthly_burn):
    _numbers(cash,monthly_burn)
    if cash<0 or monthly_burn<0:
        raise ValueError("negative cash or burn")
    return None if monthly_burn==0 else cash/monthly_burn

def dcf(fcff,wacc,growth,cash=0,debt=0):
    if not isinstance(fcff,(list,tuple)) or not fcff:
        raise ValueError("cash flows required")
    _numbers(*fcff,wacc,growth,cash,debt)
    if not 0<wacc<1 or not -1<growth<wacc or cash<0 or debt<0 or fcff[-1]<0:
        raise ValueError("invalid DCF domain")
    pv=sum(f/(1+wacc)**i for i,f in enumerate(fcff,1))
    terminal=fcff[-1]*(1+growth)/(wacc-growth)/(1+wacc)**len(fcff)
    ev=pv+terminal
    return {"enterprise_value":ev,"equity_value":ev+cash-debt,"pv_terminal":terminal}

def scenario(current_cap,market,share,margin,pe,dilution,years):
    _numbers(current_cap,market,share,margin,pe,dilution,years)
    if market<0 or not 0<=share<=1 or not 0<=margin<=1 or pe<=0 or years<=0:
        raise ValueError("invalid profitable scenario; loss requires another model")
    sales=market*share
    profit=sales*margin
    cap=profit*pe
    multiple=share_multiple(current_cap,cap,dilution)
    return {"sales":sales,"profit":profit,"future_cap":cap,"share_multiple":multiple,"annualized_return":cagr(1,multiple,years)}

def sensitivity(current_cap,market,shares,margins,pe,dilution,years):
    return [{"share":s,"margin":m,**scenario(current_cap,market,s,m,pe,dilution,years)}
            for s in shares for m in margins]

def assess(weights,ratings,risks):
    if not isinstance(risks,list) or any(r not in ("clear","unresolved","confirmed") for r in risks):
        raise ValueError("invalid risk states")
    result=score(weights,ratings)
    result["gate"]="hold" if not risks or any(r!="clear" for r in risks) else "review"
    return result
