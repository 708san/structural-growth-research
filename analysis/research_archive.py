"""Portable private research records. No network, extraction or storage service calls."""
import argparse
import hashlib
import io
import json
import re
import stat
import zipfile
from datetime import date
from pathlib import Path

MAX_FILES=200
MAX_FILE_BYTES=16*1024*1024
MAX_ARCHIVE_BYTES=64*1024*1024
HASH=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")

def require(ok,message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def valid_path(name):
    return (isinstance(name,str) and bool(name) and len(name)<=240
            and not any(c in name for c in ("\\",":","\x00"))
            and all(p not in ("",".","..",".git") for p in name.split("/"))
            and name!="manifest.json")

def metadata(m):
    require(isinstance(m,dict) and type(m.get("schema_version")) is int
            and m["schema_version"]==1,"unsupported manifest")
    require(isinstance(m.get("method_commit_at_pack"),str) and COMMIT.fullmatch(m["method_commit_at_pack"]),"full method SHA required")
    d=m.get("recorded_on")
    require(isinstance(d,str) and date.fromisoformat(d).isoformat()==d,"invalid recorded date")
    require(isinstance(m.get("purpose"),str) and bool(m["purpose"].strip()),"purpose required")
    items=m.get("files")
    require(isinstance(items,list) and 1<=len(items)<=MAX_FILES,"invalid file count")
    seen=set()
    total=0
    for item in items:
        require(isinstance(item,dict) and valid_path(item.get("path")),"invalid path")
        name=item["path"]
        require(name.casefold() not in seen,"duplicate or case-colliding path")
        seen.add(name.casefold())
        require(isinstance(item.get("sha256"),str) and HASH.fullmatch(item["sha256"]),"invalid content hash")
        require(type(item.get("bytes")) is int and 0<=item["bytes"]<=MAX_FILE_BYTES,"invalid file size")
        total+=item["bytes"]
    require(total<=MAX_ARCHIVE_BYTES,"total exceeds limit")
    return items

def verify(archive,expected_sha256=None):
    archive=Path(archive)
    require(archive.is_file() and not archive.is_symlink(),"regular archive required")
    require(archive.stat().st_size<=MAX_ARCHIVE_BYTES,"archive too large")
    data=archive.read_bytes()
    require(len(data)<=MAX_ARCHIVE_BYTES,"archive too large")
    actual=digest(data)
    if expected_sha256 is not None:
        require(isinstance(expected_sha256,str) and HASH.fullmatch(expected_sha256) and actual==expected_sha256,"archive hash mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members=z.infolist()
        require(2<=len(members)<=MAX_FILES+1,"invalid member count")
        names=set()
        for member in members:
            name=member.filename
            require(name=="manifest.json" or valid_path(name),"unsafe archive path")
            require(name.casefold() not in names,"duplicate or case-colliding member")
            names.add(name.casefold())
            mode=stat.S_IFMT(member.external_attr>>16)
            require(not member.is_dir() and mode in (0,stat.S_IFREG) and not member.flag_bits&1,"unsupported member")
            require(0<=member.file_size<=MAX_FILE_BYTES,"member too large")
        require(sum(m.file_size for m in members)<=MAX_ARCHIVE_BYTES,"expanded archive too large")
        require("manifest.json" in z.namelist(),"manifest missing")
        manifest=json.loads(z.read("manifest.json"))
        items=metadata(manifest)
        require(set(z.namelist())=={"manifest.json"}|{e["path"] for e in items},"archive member mismatch")
        for e in items:
            require(z.getinfo(e["path"]).file_size==e["bytes"],"member size mismatch")
            payload=z.read(e["path"])
            require(len(payload)==e["bytes"] and digest(payload)==e["sha256"],"member hash mismatch")
    return {"archive_sha256":actual,"external_hash_checked":expected_sha256 is not None,
            "method_commit_at_pack":manifest["method_commit_at_pack"],"recorded_on":manifest["recorded_on"],
            "files":items,"verified":True,
            "limitations":"Byte integrity only. No source truth, completeness, encryption, access-control, timestamp, persistence or cross-session certification."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--expected-sha256")
    a=p.parse_args()
    try:
        print(json.dumps(verify(a.archive,a.expected_sha256),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,UnicodeError,OSError,RuntimeError,zipfile.BadZipFile) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
