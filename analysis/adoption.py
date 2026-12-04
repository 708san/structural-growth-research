"""Conditional technology diffusion and competitive capture. No fitted forecasts."""
from analysis.metrics import finite
from analysis.industry import _row, _years, _checked, _ratio

ADOPTION_START={"initial_eligible":"quantity","initial_adopted":"quantity"}
ADOPTION_FIELDS={"new_eligible":"quantity","market_exit_rate":"ratio","retirement_rate":"ratio",
                 "renewal_rate":"ratio","conversion_rate":"ratio"}
CAPTURE_START={"initial_order_share":"ratio","initial_market_price":"money_per_quantity",
               "initial_premium":"ratio"}
CAPTURE_FIELDS={k:"ratio" for k in ("share_retention","share_conquest","premium_retention")}
CAPTURE_FIELDS.update(market_price_change="signed_ratio",premium_addition="ratio",
                      company_capacity="quantity",variable_cost="money_per_quantity",
                      fixed_cash_cost="money",capex="money",working_capital_increase="money")

def market_adoption(initial_eligible,initial_adopted,years):
    """One technology unit per eligible slot; uniform market exit."""
    _row(dict(initial_eligible=initial_eligible,initial_adopted=initial_adopted),ADOPTION_START)
    _years(years)
    if initial_adopted>initial_eligible:
        raise ValueError("adopted exceeds eligible")
    eligible,adopted=initial_eligible,initial_adopted
    out=[]
    for i,r in enumerate(years,1):
        _row(r,ADOPTION_FIELDS)
        if any(r[k]>1 for k in ADOPTION_FIELDS if k.endswith("_rate")):
            raise ValueError("adoption rate outside [0,1]")
        survival=1-r["market_exit_rate"]
        surviving=adopted*survival
        closing_eligible=eligible*survival+r["new_eligible"]
        retired=surviving*r["retirement_rate"]
        renewed=retired*r["renewal_rate"]
        converted=max(0,closing_eligible-surviving)*r["conversion_rate"]
        closing_adopted=surviving-retired+renewed+converted
        demand=renewed+converted
        # Roundoff must not create more adopted units than eligible slots.
        from math import isclose
        if closing_adopted>closing_eligible and not isclose(closing_adopted,closing_eligible,rel_tol=1e-12,abs_tol=1e-12):
            raise ValueError("adopted exceeds eligible")
        closing_adopted=min(closing_adopted,closing_eligible)
        out.append(_checked(dict(year=i,opening_eligible=eligible,opening_adopted=adopted,
            exited_adopted=adopted-surviving,retired_adopted=retired,renewed=renewed,
            switched_away=retired-renewed,converted=converted,closing_eligible=closing_eligible,
            closing_adopted=closing_adopted,penetration=_ratio(closing_adopted,closing_eligible),
            demand=demand)))
        eligible,adopted=closing_eligible,closing_adopted
    return {"years":out,"limitations":"Assumed conversion and renewal, one unit per slot; demand is requested new/replacement units, not actual industry sales."}

def competitive_capture(initial_order_share,initial_market_price,initial_premium,years,market_years):
    """Order-share and premium scenarios, constrained by firm capacity."""
    _row(dict(initial_order_share=initial_order_share,initial_market_price=initial_market_price,
              initial_premium=initial_premium),CAPTURE_START)
    if initial_order_share>1 or initial_market_price<=0:
        raise ValueError("invalid opening share or price")
    _years(years)
    if not isinstance(market_years,list) or len(market_years)!=len(years):
        raise ValueError("market horizon mismatch")
    share,price,premium=initial_order_share,initial_market_price,initial_premium
    out=[]
    for i,(r,m) in enumerate(zip(years,market_years),1):
        if not isinstance(r,dict) or set(r)!=set(CAPTURE_FIELDS):
            raise ValueError("invalid capture inputs")
        if not all(finite(v) for v in r.values()):
            raise ValueError("nonfinite capture input")
        if any(v<0 for k,v in r.items() if k not in ("market_price_change","working_capital_increase")):
            raise ValueError("negative capture input")
        if any(r[k]>1 for k in ("share_retention","share_conquest","premium_retention")) or r["market_price_change"]<=-1:
            raise ValueError("invalid capture rate")
        if not isinstance(m,dict) or m.get("year")!=i or not finite(m.get("demand")) or m["demand"]<0:
            raise ValueError("invalid market year")
        # Lost share is not reconquered within the same year.
        share=min(1,share*r["share_retention"]+(1-share)*r["share_conquest"])
        price*=1+r["market_price_change"]
        premium=premium*r["premium_retention"]+r["premium_addition"]
        if price<=0:
            raise ValueError("market price underflow")
        firm_price=price*(1+premium)
        demand=m["demand"]
        orders=demand*share
        volume=min(orders,r["company_capacity"])
        revenue=volume*firm_price
        contribution=revenue-volume*r["variable_cost"]-r["fixed_cash_cost"]
        out.append(_checked(dict(year=i,demand=demand,order_share=share,company_orders=orders,
            company_capacity=r["company_capacity"],company_volume=volume,unfilled_orders=max(0,orders-volume),
            company_volume_over_market_demand=_ratio(volume,demand),market_price=price,premium=premium,
            company_price=firm_price,revenue=revenue,cash_operating_contribution=contribution,
            cash_operating_margin=_ratio(contribution,revenue),capex=r["capex"],
            working_capital_increase=r["working_capital_increase"],
            pre_tax_pre_financing_cash_proxy=contribution-r["capex"]-r["working_capital_increase"])))
    return {"years":out,"limitations":"Share is desired orders, not installed/customer share; no competitor capacity, feedback, backlog or price inference. Premium and erosion are assumptions."}
