import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch as mock
from .repo_team import *
from .benchmark_repo import evaluation
class Guards(unittest.TestCase):
    def test_paths(self):
        for bad in ("../x.py","/x.py","C:/x.py","dir/../x.py","dir\\x.py",".git/config","a/credential.py","a/CON.py","a/COM4.py","a/proj secret.py","a/lpt9.py","a//b.py","a/./b.py", "a.py\n"):
            self.assertFalse(safe_path(bad),bad)
        self.assertTrue(safe_path("src/repair.py"))
    def test_test_protection(self):
        for p in ("tests/x.py","test_a.py","src/x_test.py","src/conftest.py","TESTS/test_hidden.py"):self.assertTrue(protected(p))
    def test_function_preserves_imports_and_signature(self):
        src="from helper import transform\n\ndef target(x):\n    return x\n"
        n=single_function(src)
        out=replace_function(src,n,"def target(x):\n    return transform(x)\n")
        self.assertTrue(out.startswith("from helper import transform"))
        with self.assertRaises(ValueError):replace_function(src,n,"def target(y): return y")
        with self.assertRaises(ValueError):replace_function(src,n,"import os\ndef target(x):return x")
        tests={"tests/test_a.py":"import unittest\nclass Test(unittest.TestCase):\n def test_target(self): self.assertEqual(target(3),6)\n"}
        self.assertEqual(extract_public_examples(tests,"target"),[{"args":[3],"expected":6}])
    def test_feedback_includes_runtime_errors(self):
        self.assertIn("UnboundLocalError",brief_feedback("test ... ERROR\nUnboundLocalError: local variable referenced before assignment"))
    def test_function_format_normalization(self):
        source="def f(x):\n    return x-1\n"
        target=single_function(source)
        self.assertEqual(replace_function(source,target,"def f(x):\n    return x+1'}"),"def f(x):\n    return x+1\n")
        self.assertEqual(replace_function(source,target,"def f(x):\n    return x+1\n\ndef helper():return 0"),"def f(x):\n    return x+1\n")
        with self.assertRaises(ValueError):replace_function(source,target,"def f(x):return x\nprint('extra')")
        with self.assertRaises(ValueError):replace_function(source,target,"def f(x):return x\ndef f(x):return x+1")
    def test_adjacent_mutation_priority(self):
        from .mutation_repair import mutations
        source="def f(x): return x > 5\n"
        changed,label=next(mutations(source))
        self.assertIn("x >= 5",changed)
        self.assertEqual(label,"comparison Gt -> GtE")
    def test_patch_roundtrip(self):
        self.assertTrue(verify_patch_roundtrip({"a.py":"x=1","b.py":"y=2\n"},{"a.py":"x=2\n","b.py":"y=3\n"}))
        self.assertFalse(verify_patch_roundtrip({"tests/a.py":"x=1"},{"tests/a.py":"x=2"}))
    def test_invalid_edit(self):
        base={"src/a.py":"x=1\n","tests/test_a.py":"x=1\n","README.md":"hi"}
        for p in ("../a.py","src/b.py","tests/test_a.py","README.md","C:/evil.py"):
            with self.assertRaises(ValueError):parse_edits({"edits":[{"path":p,"content":"x=2"}]},base)
        with self.assertRaises(SyntaxError):parse_edits({"edits":[{"path":"src/a.py","content":"def x(: pass"}]},base)
        with self.assertRaises(ValueError):parse_edits({"edits":[{"path":"src/a.py","content":"x=2"}]*2},base)
    def test_local_missing_docker(self):
        with mock("repo_mode.repo_team.shutil.which",return_value=None):
            r=DockerRunner("python@sha256:"+"a"*64)({"x.py":"raise AssertionError()"})
        self.assertEqual(r.status,"blocked")
    def test_model_selector_preference_and_missing_checkpoint(self):
        from . import local_integration as integration
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);model=root/"mock.gguf"
            with mock.object(integration,"LARGE_MODEL_PATH",model),mock.object(integration,"PROJECT",root):
                self.assertEqual(integration.available_models(),["1.5b"])
                model.write_bytes(b"fixture-not-a-real-checkpoint")
                self.assertEqual(integration.available_models(),["1.5b","4b"])
                (root/"repo_model_preference.json").write_text(json.dumps({"model":"4b"}))
                self.assertEqual(integration.available_models(),["4b","1.5b"])
    def test_hosted_disabled_without_dual_consent(self):
        from .hosted_coder import HostedCoder
        for flags in ({},{'allow_paid':True},{'allow_source_disclosure':True}):
            with self.assertRaises(RuntimeError):HostedCoder(**flags)
    def test_no_floating_image(self):
        with self.assertRaises(ValueError):DockerRunner("python:latest")
    def test_explicit_context(self):
        s=Snapshot("x",{"a.py":"from b import helper\n","b.py":"def helper():return 1\n","tests/test_a.py":"HIDDEN"},())
        ctx=s.context("helper")
        self.assertIn("Import relationships",ctx);self.assertIn("b.py",ctx);self.assertNotIn("HIDDEN",ctx)
class GitTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        def g(*args):return subprocess.run(["git","-C",str(self.root),*args],capture_output=True,check=True,text=True)
        self.g=g;g("init","-q");g("config","core.autocrlf","false");g("config","user.name","fixture");g("config","user.email","fixture@example.invalid")
        (self.root/"a.py").write_text("x=1")
        (self.root/"b.py").write_bytes(b"y=1\n")
        (self.root/"tests").mkdir();(self.root/"tests/test_a.py").write_text("test=1\n")
        (self.root/"token.txt").write_text("synthetic-example")
        if os.name!="nt":(self.root/"symlink.py").symlink_to("a.py")
        g("add",".");g("commit","-qm","fixture")
    def tearDown(self):self.temp.cleanup()
    def test_snapshot_and_worktree(self):
        (self.root/"a.py").write_text("x=99")
        s=snapshot(self.root);self.assertEqual(s.files["a.py"],"x=1");self.assertIn("token.txt",s.omitted);self.assertNotIn("token.txt",s.files)
        if os.name!="nt":self.assertIn("symlink.py",s.omitted)
        self.assertEqual((self.root/"a.py").read_text(),"x=99")
    def test_patch_git_apply_check(self):
        s=snapshot(self.root);d=patch(s.files,{"a.py":"x=2\n","b.py":"y=3\n"})
        file=self.root/"change.diff";file.write_bytes(d.encode("utf-8"))
        self.g("apply","--check",str(file));self.assertEqual((self.root/"a.py").read_text(),"x=1")
    def test_no_live_files_in_snapshot(self):
        (self.root/"new.py").write_text("z=2")
        self.assertNotIn("new.py",snapshot(self.root).files)
class Workflow(unittest.TestCase):
    def setUp(self):
        self.base={"a.py":"x=0\n","b.py":"y=0\n","tests/test_a.py":"TEST_MARKER"}
        self.snap=Snapshot("a"*40,self.base,())
    def test_team_retry_multi_file(self):
        calls=[]
        def model(role,req):
            calls.append((role,req))
            self.assertNotIn("TEST_MARKER",req)
            if role=="manager":return {"plan":"two changes"}
            if role=="QA":return {"risks":"both values"}
            if role=="developer":
                edits=[{"path":"a.py","content":"x=1\n"}]
                if sum(r=="developer" for r,_ in calls)>1:edits.append({"path":"b.py","content":"y=2\n"})
                return {"edits":edits}
            if role=="debugger":return {"hint":"b.py needs 2"}
            return {"advice":"reviewed"}
        def runner(files):
            assert files["tests/test_a.py"]=="TEST_MARKER"
            return Result("pass" if files["a.py"]=="x=1\n" and files["b.py"]=="y=2\n" else "fail","values",0)
        r=run(self.snap,"fix both",model,runner)
        self.assertEqual(r["status"],"pass");self.assertEqual(list(r["changes"]),["a.py","b.py"]);self.assertEqual(r["calls"],6)
        self.assertEqual(self.base["a.py"],"x=0\n")
    def test_blocked_no_model(self):
        def no(*a):self.fail("model used without isolated runner")
        r=run(self.snap,"fix",no,lambda f:Result("blocked","Docker unavailable",0))
        self.assertEqual(r["calls"],0)
    def test_single_no_retry(self):
        r=run(self.snap,"fix",lambda *a:{"edits":[{"path":"a.py","content":"x=1"}]},lambda f:Result("fail","not fixed",0),team=False)
        self.assertEqual(r["calls"],1);self.assertEqual(r["status"],"fail")
    def test_invalid_output_no_execution(self):
        runs=[]
        def runner(f):runs.append(f);return Result("fail","baseline",0)
        r=run(self.snap,"fix",lambda *a:{"edits":[{"path":"tests/test_a.py","content":"pass"}]},runner,team=False)
        self.assertEqual(len(runs),1);self.assertEqual(r["changes"],{})
    def test_memory_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);path=save_report(p,{"status":"pass","calls":3,"commit":self.snap.commit,"patch":"abc"})
            self.assertIn("pass; 3 calls",memory_for(p,self.snap.commit))
            (path/"report.json").write_text("{}")
            self.assertEqual(memory_for(p,self.snap.commit),"")
    def test_benchmark_no_hidden_in_model(self):
        seen=[]
        def model(role,req):
            seen.append(req);self.assertNotIn("class Hidden",req)
            if role=="developer":return {"edits":[{"path":"discount.py","content":"def discount(cents,pct): return cents-cents*pct//100\n"}]}
            return {}
        def runner(f):return Result("pass","Ran 2 tests in 0.01s\nOK",0)
        with tempfile.TemporaryDirectory() as d:
            rows=evaluation(model,runner,Path(d));self.assertEqual(len(rows),6)
            self.assertEqual(rows[0]["heldout_status"],"pass")
    def test_filewise_multi_file_and_no_test_changes(self):
        calls=[]
        def model(role,req):
            calls.append((role,req))
            if role=="developer_file":
                if "TARGET FILE: a.py" in req:return {"content":"x=1\n"}
                if "TARGET FILE: b.py" in req:return {"content":"y=2\n"}
            return {}
        def runner(f):
            self.assertEqual(f["tests/test_a.py"],"TEST_MARKER")
            passed=f["a.py"]=="x=1\n" and f["b.py"]=="y=2\n"
            return Result("pass" if passed else "fail","test_a ... ok\ntest_b ... ok" if passed else "test_a ... FAIL",0)
        report=run_filewise(self.snap,"fix both files",model,runner)
        self.assertEqual(report["status"],"pass")
        self.assertEqual(set(report["changes"]),{"a.py","b.py"})
        self.assertEqual([r for r,q in calls].count("developer_file"),2)
        self.assertEqual(self.base["a.py"],"x=0\n")
    def test_mutation_search_two_files(self):
        from .mutation_repair import search
        base={"a.py":"def subtotal(x,y):return x+y\n","b.py":"def total(x,y,z):return subtotal(x,y)-z\n","tests/test_a.py":"TEST"}
        def runner(files):
            self.assertEqual(files["tests/test_a.py"],"TEST")
            a="x * y" in files["a.py"];b=" + z" in files["b.py"]
            score=int(a)+int(a and b)
            return Result("pass" if score==2 else "fail","\n".join(["test_a ... ok" if a else "test_a ... FAIL","test_b ... ok" if a and b else "test_b ... FAIL"]),0)
        c,r,history,n=search(base,runner,runner(base),budget=20)
        self.assertEqual(r.status,"pass");self.assertEqual(set(c),{"a.py","b.py"});self.assertLessEqual(n,20)
    def test_filewise_retains_best(self):
        attempts=0
        def model(role,req):
            nonlocal attempts
            if role=="developer_file" and "TARGET FILE: a.py" in req:
                attempts+=1; return {"content":"x=1\n" if attempts==1 else "x=999\n"}
            if role=="developer_file":return {"content":"y=0\n"}
            return {}
        def runner(f):
            return Result("fail","test_a ... ok\ntest_b ... FAIL" if f["a.py"]=="x=1\n" else "test_a ... FAIL\ntest_b ... FAIL",0)
        r=run_filewise(self.snap,"fix both files",model,runner,max_attempts=3)
        self.assertEqual(r["changes"]["a.py"],"x=1\n")
        self.assertEqual(r["status"],"fail")
if __name__=="__main__":unittest.main()
