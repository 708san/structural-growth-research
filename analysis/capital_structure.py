"""Explicit basic economic-equity bridge for exchangeable operating interests.
No market quote lookup, legal conclusions, fully diluted valuation or gate changes.
"""
from datetime import date
from analysis.metrics import finite

def day(x):
    if not isinstance(x,str) or date.fromisoformat(x).isoformat()!=x:
        raise ValueError("canonical date required")
    return date.fromisoformat(x)

def economic_equity(price,listed_shares,exchangeable_units,exchange_ratio,price_date,share_date,as_of):
    """Share counts in whole units; price in one currency per listed share.
    Exchangeable units exclude interests already represented by listed shares.
    All share counts must describe the same date; the analyst verifies rights.
    """
    cutoff,pdate,sdate=day(as_of),day(price_date),day(share_date)
    if max(pdate,sdate)>cutoff:
        raise ValueError("future observation")
    if not finite(price) or price<=0 or not finite(exchange_ratio) or exchange_ratio<=0:
        raise ValueError("positive price and ratio required")
    if type(listed_shares) is not int or listed_shares<=0 or type(exchangeable_units) is not int or exchangeable_units<0:
        raise ValueError("explicit whole share and external unit counts required")
    equivalent=listed_shares+exchangeable_units*exchange_ratio
    listed=price*listed_shares
    economic=price*equivalent
    if not all(finite(x) for x in (equivalent,listed,economic)):
        raise ValueError("nonfinite result")
    return {"listed_equity":listed,"economic_equity_proxy":economic,
            "equivalent_basic_shares":equivalent,"external_equivalent_shares":equivalent-listed_shares,
            "listed_fraction_of_proxy":listed/economic,
            "price_date":price_date,"share_date":share_date,"as_of":as_of,
            "price_age_days":(cutoff-pdate).days,"share_age_days":(cutoff-sdate).days,
            "status":"same_date_basic_proxy" if pdate==sdate==cutoff else "mixed_date_basic_proxy",
            "limitations":"Equal-value exchange assumption; not fully diluted. Excludes conversion, options, other claims, tax sharing, control discounts and changes since observation dates. Do not add book minority interest again for represented units."}
