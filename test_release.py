import unittest,tempfile,json
from pathlib import Path
from setup_examples import ensure_example,DEFINITIONS
from repo_mode.repo_team import snapshot,Result,test_score,Snapshot,run_filewise
from repo_mode.quixbugs_benchmark import failing_indexes,split_indexes,test_source
class ReleaseTests(unittest.TestCase):
    def test_demo_rebuild_from_clean_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            path=ensure_example("arithmetic",root)
            self.assertIn("subtotal.py",snapshot(path).files)
            p=path/"subtotal.py";p.write_text("# user work")
            self.assertEqual(path,ensure_example("arithmetic",root))
            self.assertEqual(p.read_text(),"# user work")
    def test_unknown_example_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):ensure_example("../other",Path(d))
    def test_unittest_summary_not_truncated(self):
        r=Result("fail","...\nRan 15 tests in 0.1s\nFAILED (failures=2, errors=3)",0)
        self.assertEqual(test_score(r),10)
    def test_split_is_deterministic_disjoint(self):
        pub,hid=split_indexes(7,[4,5])
        self.assertEqual(pub,[0,1,4]);self.assertEqual(hid,[2,3,5,6])
        self.assertEqual(failing_indexes("test_case_004 (Test) ... FAIL\nERROR: test_case_005 (Test)"),[4,5])
        code=test_source("gcd",[[[1,2],1],[[2,3],1]],[1])
        self.assertIn("gcd(2, 3)",code);self.assertNotIn("gcd(1, 2)",code)
    def test_iterative_baseline_and_role_guidance(self):
        class Fake:
            supports_function_repair=True
            def __init__(self):self.calls=[]
            def __call__(self,role,request):
                self.calls.append((role,request))
                if role=="manager":return {"plan":"Preserve signature"}
                if role=="QA":return {"risks":"Check boundary"}
                if role=="developer_function":return {"code":"def f(x): return x+1\n"}
                if role=="reviewer":return {"advice":"Review"}
                return {}
        base={"f.py":"def f(x):return x-1\n","tests/test_f.py":"import unittest\nclass T(unittest.TestCase):\n def test_one(self):self.assertEqual(f(1),2)\n"}
        snap=Snapshot("fixture",base,())
        def runner(files):
            passed="x+1" in files["f.py"]
            return Result("pass" if passed else "fail","test_one ... ok" if passed else "test_one ... FAIL",0)
        team=Fake();r=run_filewise(snap,"fix",team,runner,team=True,max_attempts=2)
        self.assertEqual(r["status"],"pass")
        prompt=json.loads(next(x[1] for x in team.calls if x[0]=="developer_function"))
        self.assertIn("Preserve signature",prompt["role_advice"])
        solo=Fake();r=run_filewise(snap,"fix",solo,runner,team=False,iterative_baseline=True,max_attempts=2)
        self.assertEqual(r["status"],"pass")
        self.assertEqual([role for role,_ in solo.calls],["developer_function"])
        self.assertEqual(r["orchestration_mode"],"iterative_developer")
if __name__=="__main__":unittest.main()
