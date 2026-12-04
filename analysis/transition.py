"""Quarterly transition cash and conditional terminal earnings multiple.
Amounts and share counts must use corresponding scales. No automatic funding.
"""
from analysis.engine import cagr
from analysis.metrics import finite

START={"initial_cash":"money","initial_debt":"money","initial_convertible":"money",
       "initial_ppe":"money","initial_shares":"shares","current_cap":"money"}
TERMINAL={"terminal_pe":"multiple"}
FIELDS={k:"money" for k in ("revenue","cash_operating_contribution","depreciation",
    "capex","working_capital_increase","debt_draw","debt_repayment",
    "convertible_repayment","convertible_convert","equity_raise","late_equity_raise","minimum_cash")}
FIELDS.update(debt_rate="ratio",convertible_rate="ratio",tax_rate="ratio",
              issue_price="price_per_share",conversion_price="price_per_share")

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def numeric(values,spec,signed=()):
    check(isinstance(values,dict) and set(values)==set(spec),"input keys mismatch")
    check(all(finite(v) and (k in signed or v>=0) for k,v in values.items()),"invalid numeric input")

def transition(initial_cash,initial_debt,initial_convertible,initial_ppe,initial_shares,current_cap,terminal_pe,quarters):
    opening=dict(initial_cash=initial_cash,initial_debt=initial_debt,initial_convertible=initial_convertible,
                 initial_ppe=initial_ppe,initial_shares=initial_shares,current_cap=current_cap)
    numeric(opening,START)
    numeric(dict(terminal_pe=terminal_pe),TERMINAL)
    check(min(initial_shares,current_cap,terminal_pe)>0,"positive shares, cap and multiple required")
    check(isinstance(quarters,list) and 4<=len(quarters)<=200 and len(quarters)%4==0,"whole-year quarterly horizon required")
    # Check the complete planned path, including quarters after any cash failure.
    debt,convertible,ppe=initial_debt,initial_convertible,initial_ppe
    for q in quarters:
        numeric(q,FIELDS,("cash_operating_contribution","working_capital_increase"))
        check(all(q[k]<=1 for k in ("debt_rate","convertible_rate","tax_rate")),"rate outside [0,1]")
        check(q["equity_raise"]+q["late_equity_raise"]==0 or q["issue_price"]>0,"positive issue price required")
        check(q["convertible_convert"]==0 or q["conversion_price"]>0,"positive conversion price required")
        debt+=q["debt_draw"]-q["debt_repayment"]
        convertible-=q["convertible_repayment"]+q["convertible_convert"]
        ppe+=q["capex"]-q["depreciation"]
        check(all(finite(v) and v>=0 for v in (debt,convertible,ppe)),"repayment, conversion or depreciation exceeds balance")
    cash,debt,convertible,ppe,shares=initial_cash,initial_debt,initial_convertible,initial_ppe,initial_shares
    rows=[]
    first_gap=None
    first_negative=None
    for i,q in enumerate(quarters,1):
        checkpoints=[]
        def observe(label,balance):
            nonlocal first_gap,first_negative
            check(finite(balance),"nonfinite cash")
            gap=max(0,q["minimum_cash"]-balance)
            checkpoints.append(dict(stage=label,cash=balance,reserve_gap=gap))
            if gap>0 and first_gap is None:
                first_gap=dict(quarter=i,stage=label,gap=gap)
            if balance<0 and first_negative is None:
                first_negative=dict(quarter=i,stage=label,shortfall=-balance)
            return balance>=0
        debt+=q["debt_draw"]
        shares+=q["equity_raise"]/q["issue_price"] if q["equity_raise"] else 0
        cash_start=cash+q["debt_draw"]+q["equity_raise"]
        observe("after_opening_financing",cash_start)
        # Annual simple interest rates, one quarter on post-opening debt balances.
        interest=debt*q["debt_rate"]/4+convertible*q["convertible_rate"]/4
        ebit=q["cash_operating_contribution"]-q["depreciation"]
        pretax=ebit-interest
        tax=max(0,pretax)*q["tax_rate"]
        profit=pretax-tax
        flow=profit+q["depreciation"]-q["capex"]-q["working_capital_increase"]
        row=dict(quarter=i,cash_open=cash,revenue=q["revenue"],modeled_operating_profit=ebit,
                 modeled_net_profit=profit,interest=interest,tax=tax,
                 cash_flow_before_financing=flow,checkpoints=checkpoints,
                 cash_end=None,debt_end=None,convertible_end=None,shares_end=None,net_ppe_end=None)
        check(all(finite(v) for v in (interest,ebit,pretax,tax,profit,flow,shares)),"nonfinite result")
        rows.append(row)
        # If operations exhaust cash, later financing cannot retroactively cure the path.
        cash= cash_start+flow
        if not observe("before_closing_financing",cash):
            break
        cash+=q["late_equity_raise"]
        shares+=q["late_equity_raise"]/q["issue_price"] if q["late_equity_raise"] else 0
        observe("after_closing_equity",cash)
        cash-=q["debt_repayment"]+q["convertible_repayment"]
        if not observe("after_cash_repayments",cash):
            break
        debt-=q["debt_repayment"]
        convertible-=q["convertible_repayment"]+q["convertible_convert"]
        shares+=q["convertible_convert"]/q["conversion_price"] if q["convertible_convert"] else 0
        ppe+=q["capex"]-q["depreciation"]
        check(all(finite(v) and v>=0 for v in (debt,convertible,ppe,shares)),"nonfinite closing state")
        row.update(cash_end=cash,debt_end=debt,convertible_end=convertible,shares_end=shares,net_ppe_end=ppe,
                   original_ownership_fraction=initial_shares/shares)
    status="cash_shortfall" if first_negative else "below_reserve" if first_gap else "modeled_funded"
    valuation=None
    valuation_status="funding_hold"
    terminal_profit=None
    if status=="modeled_funded":
        terminal_profit=sum(r["modeled_net_profit"] for r in rows[-4:])
        check(finite(terminal_profit),"nonfinite terminal profit")
        if terminal_profit<=0:
            valuation_status="nonpositive_profit"
        else:
            future_cap=terminal_profit*terminal_pe
            multiple=future_cap/current_cap*(initial_shares/shares)
            check(all(finite(x) for x in (future_cap,multiple)),"nonfinite terminal valuation")
            valuation=dict(future_cap=future_cap,share_multiple=multiple,
                           annualized_price_return=cagr(1,multiple,len(quarters)/4))
            valuation_status="conditional_pe"
    return dict(status=status,first_reserve_gap=first_gap,first_negative_cash=first_negative,
                quarters=rows,terminal_trailing_profit=terminal_profit,valuation=valuation,
                valuation_status=valuation_status,
                limitations="Quarterly checkpoints only; no daily liquidity, tax loss carryforward, GAAP reconciliation, covenant/maturity enforcement, conversion options, capped calls, dividends, buybacks or financing feasibility. Interest uses quarter-start debt and simple annual rates; cash conversion at face value is assumed.")
