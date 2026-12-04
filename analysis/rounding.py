"""Conservative reconciliation of independently rounded public figures.
Not a statistical confidence interval or a correction of a disclosed figure.
"""
from decimal import Decimal, localcontext
from analysis.intake import parse

def interval(value, step):
    v,s=parse(value),parse(step)
    if s<=0:
        raise ValueError("rounding step must be positive")
    with localcontext() as ctx:
        ctx.prec=240
        return v-s/2,v+s/2

def ratio_check(numerator, numerator_step, denominator, denominator_step, reported, reported_step):
    """All quantities use compatible scales; steps assume nearest rounding.
    Closed endpoints give a conservative compatibility check.
    """
    nl,nh=interval(numerator,numerator_step)
    dl,dh=interval(denominator,denominator_step)
    rl,rh=interval(reported,reported_step)
    if dl<=0:
        raise ValueError("denominator interval must be positive")
    with localcontext() as ctx:
        ctx.prec=240
        # Test overlap by multiplication to avoid rounding the boundary ratios.
        compatible=not (all(nh<rl*d for d in (dl,dh)) or all(nl>rh*d for d in (dl,dh)))
        bounds=[n/d for n in (nl,nh) for d in (dl,dh)]
        return {"compatible":compatible,"implied_low":str(min(bounds)),"implied_high":str(max(bounds)),
                "reported_low":str(rl),"reported_high":str(rh),
                "limitations":"Assumes nearest rounding and compatible units; overlap is not source verification."}
