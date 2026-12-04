"""Conditional annual operating models. No valuation, probabilities or source inference."""
from math import isclose
from analysis.metrics import finite

SUPPLY_START = {k:"quantity" for k in ("initial_company_capacity","initial_other_capacity")}
SUPPLY_FIELDS = {k:"quantity" for k in ("demand","company_additions","company_retirements","other_additions","other_retirements")}
SUPPLY_FIELDS.update({k:"money_per_quantity" for k in ("reference_price","variable_cost")})
SUPPLY_FIELDS.update({k:"money" for k in ("fixed_cash_cost","capex","working_capital_increase")})
SUPPLY_FIELDS.update(price_response="ratio", company_price_multiplier="multiple")
RECURRING_START = {k:"quantity" for k in ("initial_installed","initial_paid")}
RECURRING_FIELDS = {"new_installs":"quantity"}
RECURRING_FIELDS.update({k:"ratio" for k in ("retirement_rate","retention_rate","activation_rate","attach_rate")})
RECURRING_FIELDS.update({k:"money_per_quantity" for k in ("equipment_price","equipment_cost","service_fee","service_cost","consumables_revenue","consumables_cost")})
RECURRING_FIELDS.update({k:"money" for k in ("fixed_cash_cost","capex","working_capital_increase")})

def _row(row, spec):
    if not isinstance(row,dict) or set(row)!=set(spec) or not all(finite(x) for x in row.values()):
        raise ValueError("invalid annual input")
    for k,x in row.items():
        if k!="working_capital_increase" and x<0:
            raise ValueError("negative "+k)
    return row

def _years(years):
    if not isinstance(years,list) or not 1<=len(years)<=50:
        raise ValueError("invalid horizon")

def _ratio(a,b):
    return a/b if b else None

def _checked(row):
    if not all(v is None or finite(v) for v in row.values()):
        raise ValueError("nonfinite output")
    return row

def supply_response(initial_company_capacity, initial_other_capacity, years):
    """Capacity additions and retirements effective at year start; no backlog."""
    _row(dict(initial_company_capacity=initial_company_capacity,initial_other_capacity=initial_other_capacity),SUPPLY_START)
    _years(years)
    company,other=initial_company_capacity,initial_other_capacity
    result=[]
    for i,raw in enumerate(years,1):
        r=_row(raw,SUPPLY_FIELDS)
        if r["company_retirements"]>company or r["other_retirements"]>other:
            raise ValueError("retirements exceed opening capacity")
        if r["reference_price"]<=0 or r["company_price_multiplier"]<=0:
            raise ValueError("reference price and premium multiplier must be positive")
        company=company-r["company_retirements"]+r["company_additions"]
        other=other-r["other_retirements"]+r["other_additions"]
        capacity=company+other
        if not finite(capacity) or capacity<=0:
            raise ValueError("positive industry capacity required")
        demand=r["demand"]
        tightness=demand/capacity
        industry_volume=min(demand,capacity)
        # Allocation is proportional to effective capacity, not a forecast of market share.
        volume=industry_volume*(company/capacity)
        price=r["reference_price"] if r["price_response"]==0 else r["reference_price"]*tightness**r["price_response"]
        firm_price=price*r["company_price_multiplier"]
        revenue=volume*firm_price
        contribution=revenue-volume*r["variable_cost"]-r["fixed_cash_cost"]
        result.append(_checked(dict(year=i,industry_capacity=capacity,company_capacity=company,
            other_capacity=other,demand=demand,tightness=tightness,industry_volume=industry_volume,
            unmet_demand=max(0,demand-capacity),unused_capacity=max(0,capacity-demand),
            company_volume=volume,company_utilization=_ratio(volume,company),industry_price=price,
            company_price=firm_price,revenue=revenue,cash_operating_contribution=contribution,
            cash_operating_margin=_ratio(contribution,revenue),capex=r["capex"],
            working_capital_increase=r["working_capital_increase"],
            pre_tax_pre_financing_cash_proxy=contribution-r["capex"]-r["working_capital_increase"])))
    return {"years":result,"limitations":"Homogeneous output, pro-rata volume, assumed price curve; no inventory, depreciation, tax, debt or valuation."}

def recurring_base(initial_installed, initial_paid, years):
    """One paid relationship per installed unit; annual average paid units."""
    _row(dict(initial_installed=initial_installed,initial_paid=initial_paid),RECURRING_START)
    if initial_paid>initial_installed:
        raise ValueError("paid exceeds installed")
    _years(years)
    installed,paid=initial_installed,initial_paid
    result=[]
    for i,raw in enumerate(years,1):
        r=_row(raw,RECURRING_FIELDS)
        if any(r[k]>1 for k in ("retirement_rate","retention_rate","activation_rate","attach_rate")):
            raise ValueError("rate outside [0,1]")
        survival=1-r["retirement_rate"]
        surviving_installed=installed*survival
        surviving_paid=paid*survival
        retained=surviving_paid*r["retention_rate"]
        # Churned contracts are not reactivated in the same year.
        activated=(surviving_installed-surviving_paid)*r["activation_rate"]
        attached=r["new_installs"]*r["attach_rate"]
        closing_installed=surviving_installed+r["new_installs"]
        closing_paid=retained+activated+attached
        if closing_paid>closing_installed and not isclose(closing_paid,closing_installed,rel_tol=1e-12,abs_tol=1e-12):
            raise ValueError("paid exceeds installed")
        closing_paid=min(closing_paid,closing_installed)
        average_paid=paid/2+closing_paid/2
        equipment=r["new_installs"]*r["equipment_price"]
        service=average_paid*r["service_fee"]
        consumables=average_paid*r["consumables_revenue"]
        recurring=service+consumables
        revenue=equipment+recurring
        contribution=revenue-r["new_installs"]*r["equipment_cost"]-average_paid*(r["service_cost"]+r["consumables_cost"])-r["fixed_cash_cost"]
        result.append(_checked(dict(year=i,opening_installed=installed,opening_paid=paid,
            retired_installed=installed-surviving_installed,retired_paid=paid-surviving_paid,
            churned_paid=surviving_paid-retained,retained_paid=retained,activated_paid=activated,
            attached_paid=attached,closing_installed=closing_installed,closing_paid=closing_paid,
            average_paid=average_paid,paid_penetration=_ratio(closing_paid,closing_installed),
            equipment_revenue=equipment,service_revenue=service,consumables_revenue=consumables,
            recurring_revenue=recurring,recurring_share=_ratio(recurring,revenue),revenue=revenue,
            cash_operating_contribution=contribution,cash_operating_margin=_ratio(contribution,revenue),
            capex=r["capex"],working_capital_increase=r["working_capital_increase"],
            pre_tax_pre_financing_cash_proxy=contribution-r["capex"]-r["working_capital_increase"])))
        installed,paid=closing_installed,closing_paid
    return {"years":result,"limitations":"Uniform retirement and linear in-year timing; one paid relationship per unit; no deferred revenue, depreciation, tax, debt or valuation."}

ANNUAL_MODELS = {"supply_response":(supply_response,SUPPLY_START,SUPPLY_FIELDS),
                 "recurring_base":(recurring_base,RECURRING_START,RECURRING_FIELDS)}
