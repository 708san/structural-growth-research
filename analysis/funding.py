"""Annual cash bridge; financing assumptions are not forecasts."""
from analysis.engine import _numbers

def funding_path(initial_cash, initial_shares, years):
    _numbers(initial_cash,initial_shares)
    if initial_cash<0 or initial_shares<=0 or not isinstance(years,list) or not years:
        raise ValueError("invalid initial state")
    cash,shares=initial_cash,initial_shares
    rows=[]
    for i,y in enumerate(years,1):
        keys={"revenue","gross_margin","cash_opex","capex","working_capital_increase","cash_tax","cash_interest","debt_net_flow","equity_raise","issue_price","minimum_cash"}
        if not isinstance(y,dict) or set(y)!=keys:
            raise ValueError("annual inputs mismatch")
        _numbers(*y.values())
        if not 0<=y["gross_margin"]<=1 or any(y[k]<0 for k in keys-{"gross_margin","working_capital_increase","debt_net_flow"}):
            raise ValueError("invalid annual input")
        if y["equity_raise"]>0 and y["issue_price"]<=0:
            raise ValueError("positive issue price required")
        operating=y["revenue"]*y["gross_margin"]-y["cash_opex"]
        flow=operating-y["capex"]-y["working_capital_increase"]-y["cash_tax"]-y["cash_interest"]
        before=cash+flow+y["debt_net_flow"]
        cash=before+y["equity_raise"]
        if y["equity_raise"]:
            shares+=y["equity_raise"]/y["issue_price"]
        _numbers(cash,shares,flow,before)
        rows.append({"year":i,"cash_operating_surplus":operating,"cash_flow_before_financing":flow,"cash_before_equity":before,"cash_end":cash,"funding_gap":max(0,y["minimum_cash"]-cash),"shares_end":shares,"original_ownership_fraction":initial_shares/shares})
        if cash<0:
            break
    status="cash_shortfall" if cash<0 else "below_reserve" if any(r["funding_gap"]>0 for r in rows) else "modeled_funded"
    return {"status":status,"years":rows,"first_cash_surplus_year":next((r["year"] for r in rows if r["cash_operating_surplus"]>=0),None)}

def funding_valuation(initial_cash, initial_shares, years, current_cap, terminal_profit, terminal_pe):
    """Conditional terminal price; stop on funding gaps rather than invent financing."""
    _numbers(current_cap,terminal_profit,terminal_pe)
    if current_cap<=0 or terminal_pe<=0 or terminal_profit<0:
        raise ValueError("invalid terminal profit model")
    result=funding_path(initial_cash,initial_shares,years)
    result["valuation"]=None
    if result["status"]=="modeled_funded":
        from analysis.engine import cagr
        terminal_cap=terminal_profit*terminal_pe
        last=result["years"][-1]
        multiple=terminal_cap/current_cap*last["original_ownership_fraction"]
        _numbers(terminal_cap,multiple)
        result["valuation"]={"future_cap":terminal_cap,"share_multiple":multiple,
                             "annualized_price_return":cagr(1,multiple,len(years))}
    return result
