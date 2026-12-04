import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from analysis.research_archive import verify

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"test.zip"
        self.payload=b"fictional research"
        self.m={"schema_version":1,"method_commit_at_pack":"a"*40,"recorded_on":"2025-12-31",
                "purpose":"Synthetic only","files":[{"path":"R1/handoff.md","sha256":hashlib.sha256(self.payload).hexdigest(),"bytes":len(self.payload)}]}

    def write(self,extra=None,payload=None):
        with zipfile.ZipFile(self.path,"w") as z:
            z.writestr("manifest.json",json.dumps(self.m))
            z.writestr("R1/handoff.md",self.payload if payload is None else payload)
            if extra:
                z.writestr(extra,b"extra")

    def test_exact_retrieval(self):
        self.write()
        h=hashlib.sha256(self.path.read_bytes()).hexdigest()
        r=verify(self.path,h)
        self.assertTrue(r["verified"])
        self.assertTrue(r["external_hash_checked"])
        self.assertEqual(len(r["files"]),1)
        self.assertFalse(verify(self.path)["external_hash_checked"])

    def test_external_hash(self):
        self.write()
        with self.assertRaises(ValueError):
            verify(self.path,"0"*64)

    def test_modified_content(self):
        self.write(payload=b"x"*len(self.payload))
        with self.assertRaises(ValueError):
            verify(self.path)

    def test_extra_or_unsafe_path(self):
        for name in ("other.txt","../outside","/absolute","R1/HANDOFF.md","R1/../outside"):
            self.write(extra=name)
            with self.subTest(name=name),self.assertRaises(ValueError):
                verify(self.path)

    def test_missing_member(self):
        self.m["files"].append({"path":"missing.txt","sha256":"0"*64,"bytes":0})
        self.write()
        with self.assertRaises(ValueError):
            verify(self.path)

    def test_invalid_method_or_date(self):
        for key,value in (("method_commit_at_pack","main"),("recorded_on","20251231")):
            old=self.m[key]
            self.m[key]=value
            self.write()
            with self.subTest(key=key),self.assertRaises(ValueError):
                verify(self.path)
            self.m[key]=old

    def test_symlink_member(self):
        with zipfile.ZipFile(self.path,"w") as z:
            z.writestr("manifest.json",json.dumps(self.m))
            info=zipfile.ZipInfo("R1/handoff.md")
            info.create_system=3
            info.external_attr=0o120777<<16
            z.writestr(info,self.payload)
        with self.assertRaises(ValueError):
            verify(self.path)

    def test_limit(self):
        self.m["files"][0]["bytes"]=17*1024*1024
        self.write()
        with self.assertRaises(ValueError):
            verify(self.path)
