"""Conditional single-business bridge from annual operating output to equity value."""
from analysis.metrics import finite
from analysis.engine import cagr

LINK_START={"initial_cash":"money","initial_debt":"money","initial_ppe":"money",
            "initial_shares":"shares","current_cap":"money"}
LINK_FIELDS={k:"money" for k in ("depreciation","debt_draw","debt_repayment","equity_raise","minimum_cash")}
LINK_FIELDS.update(interest_rate="ratio",tax_rate="ratio",issue_price="price_per_share")
LINK_TERMINAL={"terminal_pe":"multiple"}

def numbers(row,spec):
    if not isinstance(row,dict) or set(row)!=set(spec) or not all(finite(v) and v>=0 for v in row.values()):
        raise ValueError("invalid linked finance inputs")

def linked_finance(operating_years, initial_cash, initial_debt, initial_ppe, initial_shares,
                   current_cap, terminal_pe, years):
    numbers(dict(initial_cash=initial_cash,initial_debt=initial_debt,initial_ppe=initial_ppe,
                 initial_shares=initial_shares,current_cap=current_cap),LINK_START)
    numbers(dict(terminal_pe=terminal_pe),LINK_TERMINAL)
    if min(initial_shares,current_cap,terminal_pe)<=0:
        raise ValueError("positive shares, market cap and terminal PE required")
    if not isinstance(operating_years,list) or not isinstance(years,list) or not 1<=len(years)==len(operating_years)<=50:
        raise ValueError("linked horizons mismatch")
    # Validate the entire path, even if cash failure occurs in an early year.
    cash,debt,ppe,shares=initial_cash,initial_debt,initial_ppe,initial_shares
    rows=[]
    first_gap=None
    for i,(op,y) in enumerate(zip(operating_years,years),1):
        numbers(y,LINK_FIELDS)
        if y["tax_rate"]>1 or y["interest_rate"]>1:
            raise ValueError("rate outside [0,1]")
        if y["equity_raise"]>0 and y["issue_price"]<=0:
            raise ValueError("positive issue price required")
        needed={"revenue","cash_operating_contribution","capex","working_capital_increase"}
        if not isinstance(op,dict) or not needed<=set(op) or op.get("year")!=i or not all(finite(op[k]) for k in needed):
            raise ValueError("invalid operating row")
        if op["revenue"]<0 or op["capex"]<0:
            raise ValueError("negative revenue or capex")
        debt_end=debt+y["debt_draw"]-y["debt_repayment"]
        if debt_end<0:
            raise ValueError("repayment exceeds available debt")
        ppe_end=ppe+op["capex"]-y["depreciation"]
        if ppe_end<0:
            raise ValueError("depreciation exceeds available net PPE")
        interest=(debt/2+debt_end/2)*y["interest_rate"]
        ebit=op["cash_operating_contribution"]-y["depreciation"]
        pretax=ebit-interest
        tax=max(0,pretax)*y["tax_rate"]
        profit=pretax-tax
        pre_financing=profit+y["depreciation"]-op["capex"]-op["working_capital_increase"]
        before_equity=cash+pre_financing+y["debt_draw"]-y["debt_repayment"]
        cash_end=before_equity+y["equity_raise"]
        shares_end=shares+(y["equity_raise"]/y["issue_price"] if y["equity_raise"] else 0)
        gap=max(0,y["minimum_cash"]-cash_end)
        row=dict(year=i,revenue=op["revenue"],cash_operating_contribution=op["cash_operating_contribution"],
                 depreciation=y["depreciation"],modeled_operating_profit=ebit,interest=interest,
                 modeled_pretax_profit=pretax,tax=tax,modeled_net_profit=profit,
                 capex=op["capex"],working_capital_increase=op["working_capital_increase"],
                 cash_flow_before_financing=pre_financing,cash_open=cash,cash_before_equity=before_equity,
                 cash_end=cash_end,debt_open=debt,debt_end=debt_end,net_ppe_end=ppe_end,
                 shares_end=shares_end,original_ownership_fraction=initial_shares/shares_end,funding_gap=gap)
        if not all(finite(v) for v in row.values()):
            raise ValueError("nonfinite linked result")
        if first_gap is None and gap>0:
            first_gap=i
        rows.append(row)
        cash,debt,ppe,shares=cash_end,debt_end,ppe_end,shares_end
    # Negative cash means subsequent rows are counterfactual; do not expose them as a funded path.
    first_negative=next((r["year"] for r in rows if r["cash_end"]<0),None)
    status="cash_shortfall" if first_negative is not None else "below_reserve" if first_gap is not None else "modeled_funded"
    valuation=None
    valuation_status="funding_hold"
    if status=="modeled_funded":
        if rows[-1]["modeled_net_profit"]<=0:
            valuation_status="nonpositive_profit"
        else:
            future_cap=rows[-1]["modeled_net_profit"]*terminal_pe
            multiple=future_cap/current_cap*rows[-1]["original_ownership_fraction"]
            if not all(finite(v) for v in (future_cap,multiple)):
                raise ValueError("nonfinite terminal valuation")
            valuation=dict(future_cap=future_cap,share_multiple=multiple,
                           annualized_price_return=cagr(1,multiple,len(years)))
            valuation_status="conditional_pe"
    return {"status":status,"first_reserve_gap_year":first_gap,"first_negative_cash_year":first_negative,
            "years":rows[:first_negative] if first_negative else rows,
            "valuation":valuation,"valuation_status":valuation_status,
            "limitations":"Single-business simplified annual model; no intrayear liquidity, tax losses, dividends, working capital balance, nonoperating income, or financing feasibility guarantee."}
