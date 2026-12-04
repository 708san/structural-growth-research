"""Validate annual forecast sequence and consistent per-row periods."""
from datetime import date,timedelta

def annual_periods(rows,observations,cutoff):
    periods=[]
    for row in rows:
        selected=[observations[v["observation_id"]] for v in row.values()]
        dates={(date.fromisoformat(o["period_start"]),date.fromisoformat(o["period_end"])) for o in selected}
        if len(dates)!=1:
            raise ValueError("funding row contains inconsistent periods")
        start,end=dates.pop()
        if start<=cutoff or not 364<=(end-start).days+1<=371:
            raise ValueError("funding forecast must be a future annual period")
        if any(o["kind"]=="actual" for o in selected):
            raise ValueError("future funding inputs cannot be actuals")
        if periods and start!=periods[-1][1]+timedelta(days=1):
            raise ValueError("funding periods must be contiguous")
        periods.append((start,end))
    if not periods or periods[0][0]!=cutoff+timedelta(days=1):
        raise ValueError("forecast must start immediately after cutoff; use aligned fiscal cutoff")
    return [{"start":s.isoformat(),"end":e.isoformat()} for s,e in periods]

def quarterly_periods(rows,observations,cutoff):
    """Four contiguous 13-week/calendar-like quarters per model year."""
    periods=[]
    for row in rows:
        selected=[observations[v["observation_id"]] for v in row.values()]
        dates={(date.fromisoformat(o["period_start"]),date.fromisoformat(o["period_end"])) for o in selected}
        if len(dates)!=1 or any(o["kind"]=="actual" for o in selected):
            raise ValueError("quarter requires aligned forecast observations")
        start,end=dates.pop()
        if not 89<=(end-start).days+1<=98:
            raise ValueError("quarter duration must be 89-98 days")
        if start!=(periods[-1][1] if periods else cutoff)+timedelta(days=1):
            raise ValueError("quarter sequence must start after cutoff and be contiguous")
        periods.append((start,end))
    if not periods or len(periods)%4:
        raise ValueError("whole-year quarterly horizon required")
    for i in range(0,len(periods),4):
        if not 364<=(periods[i+3][1]-periods[i][0]).days+1<=371:
            raise ValueError("four-quarter year duration mismatch")
    return [{"start":s.isoformat(),"end":e.isoformat()} for s,e in periods]
