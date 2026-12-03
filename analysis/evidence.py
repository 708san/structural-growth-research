"""Structural evidence checks, not semantic verification."""
from datetime import date
from urllib.parse import urlparse

def validate(record):
    errors=[]
    try:
        cutoff=date.fromisoformat(record["as_of"])
    except (KeyError,TypeError,ValueError):
        return ["invalid as_of"]
    sources={}
    for s in record.get("sources",[]):
        sid=s.get("id")
        if not isinstance(sid,str) or not sid or sid in sources:
            errors.append("invalid or duplicate source ID")
            continue
        sources[sid]=s
        url=urlparse(s.get("url",""))
        if url.scheme not in ("http","https") or not url.netloc:
            errors.append(f"{sid}: invalid URL")
        try:
            published=date.fromisoformat(s["published"])
            accessed=date.fromisoformat(s["accessed"])
            if published>cutoff or accessed<published:
                errors.append(f"{sid}: temporal inconsistency")
        except (KeyError,TypeError,ValueError):
            errors.append(f"{sid}: missing or invalid date")
        if not s.get("locator"):
            errors.append(f"{sid}: missing locator")
    seen=set()
    for c in record.get("claims",[]):
        cid=c.get("id")
        if not isinstance(cid,str) or not cid or cid in seen:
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
        if not c.get("text"):
            errors.append(f"{cid}: missing text")
    return errors
