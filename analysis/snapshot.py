"""Manifest of tracked Git blobs; verify transferred bytes without network or execution."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

SHA=re.compile(r"[0-9a-f]{40}\Z")
REQUIRED={"AGENTS.md","OPERATIONS.md","analysis/run.py","methodology/rubric.json"}

def require(ok,message):
    if not ok:
        raise ValueError(message)

def valid_path(name):
    return isinstance(name,str) and bool(name) and "\\" not in name and ":" not in name and "\x00" not in name and not name.startswith("/") and all(p not in ("",".","..",".git") for p in name.split("/"))

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])

def manifest(root,commit):
    require(isinstance(commit,str) and SHA.fullmatch(commit) is not None,"full SHA-1 commit required")
    resolved=git(root,"rev-parse","--verify",commit+"^{commit}").decode().strip()
    require(resolved==commit,"commit mismatch")
    entries=[]
    for line in git(root,"ls-tree","-r","-z",commit).split(b"\0"):
        if not line:
            continue
        meta,raw=line.split(b"\t",1)
        mode,kind,sha=meta.decode("ascii").split()
        name=raw.decode("utf-8")
        require(valid_path(name) and kind=="blob" and mode in ("100644","100755"),"unsupported tree entry: "+name)
        entries.append({"path":name,"git_blob_sha1":sha,"mode":mode})
    require(REQUIRED<=set(e["path"] for e in entries),"incomplete research tree")
    return {"schema_version":1,"commit":commit,"files":entries}

def blob_sha(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()

def verify(root,record,expected_commit):
    require(isinstance(record,dict) and type(record.get("schema_version")) is int and record["schema_version"]==1,"unsupported manifest")
    require(isinstance(expected_commit,str) and SHA.fullmatch(expected_commit) and record.get("commit")==expected_commit,"commit mismatch")
    items=record.get("files")
    require(isinstance(items,list) and bool(items),"empty manifest")
    seen=set()
    root=Path(root).resolve()
    missing=[]
    mismatches=[]
    for e in items:
        require(isinstance(e,dict) and valid_path(e.get("path")) and e["path"] not in seen,"invalid or duplicate manifest path")
        require(isinstance(e.get("git_blob_sha1"),str) and SHA.fullmatch(e["git_blob_sha1"]) and e.get("mode") in ("100644","100755"),"invalid manifest entry")
        name=e["path"]
        seen.add(name)
        path=root/name
        # Reject symlinks anywhere in the relative path, not merely at the final leaf.
        require(not any((root.joinpath(*PurePosixPath(name).parts[:i])).is_symlink() for i in range(1,len(PurePosixPath(name).parts)+1)),"symlink in snapshot")
        if not path.is_file():
            missing.append(name)
        elif blob_sha(path.read_bytes())!=e["git_blob_sha1"]:
            mismatches.append(name)
    require(REQUIRED<=seen,"incomplete manifest")
    # A clean directory prevents unexpected Python files from being imported.
    extra=[]
    for p in root.rglob("*"):
        relative=p.relative_to(root).as_posix()
        if p.is_symlink() or (not p.is_dir() and relative not in seen):
            extra.append(relative)
    return {"commit":expected_commit,"expected_files":len(seen),"missing":sorted(missing),
            "mismatches":sorted(mismatches),"extra":sorted(extra),
            "verified":not (missing or mismatches or extra),
            "limitations":"Checks bytes against supplied manifest, not independent manifest authenticity, executable modes or runtime safety."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("manifest")
    a.add_argument("root",type=Path)
    a.add_argument("commit")
    b=sub.add_parser("verify")
    b.add_argument("root",type=Path)
    b.add_argument("manifest",type=Path)
    b.add_argument("commit")
    args=p.parse_args()
    try:
        result=manifest(args.root,args.commit) if args.command=="manifest" else verify(args.root,json.loads(args.manifest.read_text(encoding="utf-8")),args.commit)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        if args.command=="verify" and not result["verified"]:
            raise SystemExit(1)
    except (ValueError,TypeError,KeyError,UnicodeError,OSError,subprocess.CalledProcessError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    main()
