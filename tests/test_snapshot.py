import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from analysis.snapshot import manifest,verify,blob_sha,REQUIRED

class SnapshotTests(unittest.TestCase):
    def test_roundtrip_and_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp)/"repo"
            clean=Path(tmp)/"clean"
            repo.mkdir()
            clean.mkdir()
            subprocess.run(["git","init","-q",str(repo)],check=True)
            for name in REQUIRED:
                for root in (repo,clean):
                    p=root/name
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_text(name+"\n",encoding="utf-8")
            subprocess.run(["git","-C",str(repo),"add","."],check=True)
            subprocess.run(["git","-C",str(repo),"-c","user.name=Test","-c","user.email=test@example.org","commit","-qm","fixture"],check=True)
            sha=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"]).decode().strip()
            m=manifest(repo,sha)
            self.assertTrue(verify(clean,m,sha)["verified"])
            (clean/"AGENTS.md").write_text("changed")
            self.assertEqual(verify(clean,m,sha)["mismatches"],["AGENTS.md"])
            (clean/"AGENTS.md").unlink()
            self.assertEqual(verify(clean,m,sha)["missing"],["AGENTS.md"])
            (clean/"unexpected.py").write_text("pass")
            self.assertEqual(verify(clean,m,sha)["extra"],["unexpected.py"])
            with self.assertRaises(ValueError):
                verify(clean,m,"a"*40)
    def test_traversal_duplicate_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            m={"schema_version":1,"commit":"a"*40,"files":[{"path":name,"mode":"100644","git_blob_sha1":blob_sha(b"x")} for name in sorted(REQUIRED)]}
            for name in ("../evil","/etc/passwd","a/../b","a\\b",m["files"][0]["path"]):
                bad=dict(m,files=m["files"]+[{"path":name,"mode":"100644","git_blob_sha1":"b"*40}])
                with self.subTest(name=name),self.assertRaises(ValueError):
                    verify(root,bad,"a"*40)
            (root/"AGENTS.md").symlink_to(root/"outside")
            with self.assertRaises(ValueError):
                verify(root,m,"a"*40)
    def test_blob_reference(self):
        self.assertEqual(blob_sha(b"hello\n"),"ce013625030ba8dba906f756967f9e9ca394464a")
