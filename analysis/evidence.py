"""Structural evidence checks, not semantic verification."""
from datetime import date
from urllib.parse import urlparse

def nonblank(x):
    return isinstance(x,str) and bool(x.strip())

def validate(record):
    errors=[]
    if not isinstance(record,dict):
        return ["record must be object"]
    try:
        cutoff=date.fromisoformat(record["as_of"])
    except (KeyError,TypeError,ValueError):
        return ["invalid as_of"]
    for k in ("sources","claims"):
        if not isinstance(record.get(k),list) or not all(isinstance(x,dict) for x in record[k]):
            return ["invalid "+k]
    sources={}
    for s in record["sources"]:
        sid=s.get("id")
        if not nonblank(sid) or sid in sources:
            errors.append("invalid or duplicate source ID")
            continue
        sources[sid]=s
        try:
            url=urlparse(s.get("url",""))
            if url.scheme not in ("http","https") or not url.hostname or url.username or url.password or any(c.isspace() for c in s["url"]):
                raise ValueError
        except (TypeError,ValueError,AttributeError,KeyError):
            errors.append(f"{sid}: invalid URL")
        try:
            published=date.fromisoformat(s["published"])
            accessed=date.fromisoformat(s["accessed"])
            if published>cutoff or accessed<published:
                errors.append(f"{sid}: temporal inconsistency")
        except (KeyError,TypeError,ValueError):
            errors.append(f"{sid}: missing or invalid date")
        if not nonblank(s.get("locator")):
            errors.append(f"{sid}: missing locator")
    seen=set()
    for c in record["claims"]:
        cid=c.get("id")
        if not nonblank(cid) or cid in seen:
            errors.append("invalid or duplicate claim ID")
            continue
        seen.add(cid)
        kind=c.get("kind")
        if kind not in ("fact","company_claim","third_party","inference","hypothesis","unknown"):
            errors.append(f"{cid}: invalid kind")
        refs=c.get("source_ids",[])
        if not isinstance(refs,list) or any(not isinstance(r,str) or r not in sources for r in refs):
            errors.append(f"{cid}: unresolved source")
        if kind in ("fact","company_claim","third_party") and not refs:
            errors.append(f"{cid}: evidence required")
        if not nonblank(c.get("text")):
            errors.append(f"{cid}: missing text")
    return errors
