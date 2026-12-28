"""Offline tests: controlled execution, orchestration gates, hidden-test separation."""
import json,tempfile,unittest
from pathlib import Path
from safe_runner import evaluate,validate,PolicyError,BudgetError
from tickets import CATALOG,custom_ticket,verify_generated
from agent_team import Team,grade,research,verify

class InterpreterTests(unittest.TestCase):
    def run_code(self,body,args=None,params=("a",)):
        return evaluate("def f("+",".join(params)+"):\n"+body,"f",params,[] if args is None else args)[0]
    def test_integer_and_if(self):
        self.assertEqual(self.run_code("    return a*2 if a>0 else -a",[4]),8)
    def test_list_comprehension(self):
        self.assertEqual(self.run_code("    return [x*2 for x in a if x>0]",[[-2,1,3]]),[2,6])
    def test_dict_and_loop(self):
        self.assertEqual(self.run_code("    out={}\n    for x in a:\n        out[x]=out.get(x,0)+1\n    return out",[["a","b","a"]]),{"a":2,"b":1})
    def test_tuple_unpack_and_sort(self):
        self.assertEqual(self.run_code("    out=[]\n    for x,y in sorted(a):\n        out.append(x+y)\n    return out",[[[2,1],[0,1]]]),[1,3])
    def test_inputs_not_mutated(self):
        a=[[1,2]]
        self.assertEqual(self.run_code("    a.append(3)\n    return a",a),[1,2,3]);self.assertEqual(a,[[1,2]])
    def test_forbidden_import(self):
        with self.assertRaises(PolicyError):self.run_code("    import os\n    return 1",[0])
    def test_forbidden_open(self):
        with self.assertRaises(PolicyError):self.run_code("    return open(a)",["secret"])
    def test_forbidden_dunder(self):
        with self.assertRaises(PolicyError):self.run_code("    return a.__class__",[0])
    def test_forbidden_eval(self):
        with self.assertRaises(PolicyError):self.run_code("    return eval(a)",["1"])
    def test_invalid_function_signature(self):
        with self.assertRaises(PolicyError):validate("def f(x):\n    return x\n","f",["a"])
    def test_forbidden_lambda(self):
        with self.assertRaises(PolicyError):self.run_code("    return (lambda x:x)(a)",[1])
    def test_loop_budget(self):
        with self.assertRaises(BudgetError):self.run_code("    while True:\n        pass\n    return a",[1])
    def test_range_budget(self):
        with self.assertRaises(BudgetError):self.run_code("    return range(10000000)",[0])
    def test_repetition_budget(self):
        with self.assertRaises(BudgetError):self.run_code("    return a*10000000",["x"])
    def test_power_budget(self):
        with self.assertRaises(BudgetError):self.run_code("    return 2**10000000",[0])
    def test_cycle_rejected(self):
        with self.assertRaises(PolicyError):self.run_code("    a.append(a)\n    return a",[[]])
    def test_structural_budget(self):
        with self.assertRaises(BudgetError):self.run_code("    x=[a]\n    for i in range(15):\n        x=[x]*256\n    return x",[1])
    def test_safe_comparison_trace(self):
        t=CATALOG["longest"];r=grade(t,"def longest_run(text):\n    if len(text)>1:\n        return 0\n    return 0\n",t.public)
        self.assertIn("comparison_trace",r["cases"][0])

class Fake:
    def __init__(self,answers):self.answers=list(answers);self.payloads=[]
    def json(self,system,payload,schema,max_tokens=400):
        self.payloads.append((system,payload))
        if not self.answers:raise AssertionError("Unexpected agent call")
        return self.answers.pop(0)
def plan():return {"strategy":"repair","priority":"Fix public examples"}
def qa(args,expected):return {"args_json":json.dumps(args),"expected_json":json.dumps(expected)}
def dev(code):return {"code":code,"summary":"Fix logic"}
def review(accept=True):return {"decision":"accept","args_json":"none","expected_json":"none"} if accept else None
STOCK="def merge_stock(initial,updates):\n    result=dict(initial)\n    for name,delta in updates:\n        result[name]=result.get(name,0)+delta\n    return result"
CHUNKS="def chunk(items,size):\n    if size<=0:\n        return []\n    return [items[i:i+size] for i in range(0,len(items),size)]"
UNIQUE="def stable_unique(items):\n    out=[]\n    for x in items:\n        if x not in out:\n            out.append(x)\n    return out"

class OrchestrationTests(unittest.TestCase):
    def test_qwen_roles_and_qa_grounded(self):
        t=CATALOG["stock"];model=Fake([plan(),qa([{"x":1},[["x",3]]],{"x":4}),dev(STOCK),review()])
        r,s=Team(model).run(t)
        self.assertTrue(r["solved"]);self.assertEqual(r["agent_calls"],4)
        self.assertEqual(len(r["qa_cases"]),1);self.assertEqual(r["heldout"]["passed"],r["heldout"]["total"])
        self.assertEqual(r["events"][-2]["kind"],"frozen")
    def test_retry_manager_stop_override_debugger_and_success(self):
        t=CATALOG["chunks"];model=Fake([plan(),qa([[6,7,8],2],[[6,7],[8]]),
                    dev(t.original),{"action":"stop","reason":"Wrong"}, {"diagnosis":"off by one","repair_hint":"Include last partial chunk"},
                    dev(CHUNKS),review()])
        r,s=Team(model).run(t)
        self.assertTrue(r["solved"]);self.assertEqual(len(r["attempts"]),2)
        self.assertTrue(any(e["kind"]=="guard_override" for e in r["events"]))
        self.assertTrue(any(e["role"]=="Debugger" for e in r["events"]))
        self.assertIn("failed_tests",model.payloads[5][1]["debug_feedback"])
    def test_runtime_exception_is_recorded_as_failed_case(self):
        t=CATALOG["stock"]
        source="def merge_stock(initial,updates):\n    for key in initial:\n        initial.pop(key)\n    return initial"
        result=grade(t,source,t.public)
        self.assertTrue(result["valid_code"])
        self.assertTrue(any("RuntimeError" in c.get("error","") for c in result["cases"]))
    def test_qa_nested_bool_not_fake_numeric(self):
        t=CATALOG["stock"]
        self.assertFalse(verify_generated(t,[{},[["x",1]]],{"x":True}))
    def test_wrong_qa_expected_rejected(self):
        t=CATALOG["stock"];self.assertFalse(verify_generated(t,[{"x":1},[["x",3]]],{"x":100}))
        m=Fake([plan(),qa([{"x":1},[["x",3]]],{"x":100}),dev(STOCK),review()])
        r,_=Team(m).run(t);self.assertEqual(r["qa_cases"],[]);self.assertTrue(r["solved"])
    def test_hidden_overlap_qa_rejected(self):
        t=CATALOG["stock"];h=t.heldout[0]
        m=Fake([plan(),qa(h.args,h.expected),dev(STOCK),review()])
        r,_=Team(m).run(t);self.assertEqual(r["qa_cases"],[])
    def test_single_one_model_call(self):
        m=Fake([dev(UNIQUE)]);r,_=Team(m).run(CATALOG["unique"],"single")
        self.assertTrue(r["solved"]);self.assertEqual(r["agent_calls"],1);self.assertIsNone(r["review_accepted"])
    def test_unsafe_candidate_not_exported(self):
        m=Fake([dev("def stable_unique(items):\n    return open('secret')")])
        with tempfile.TemporaryDirectory() as tmp:
            d,r=research(CATALOG["unique"],mode="single",root=Path(tmp),llm=m)
            self.assertFalse(r["solved"]);self.assertFalse((d/"candidate.py.txt").exists());verify(Path(tmp),d.name)
    def test_reviewer_gate_required(self):
        m=Fake([plan(),qa([[9,9,2]],[9,2]),dev(UNIQUE),review(False)])
        r,_=Team(m).run(CATALOG["unique"],"team",1)
        self.assertFalse(r["solved"]);self.assertEqual(r["heldout"]["passed"],r["heldout"]["total"])
    def test_reviewer_verified_counterexample_triggers_repair(self):
        t=CATALOG["unique"]
        flawed="def stable_unique(items):\n    if len(items)==2:\n        return items\n    out=[]\n    for x in items:\n        if x not in out:\n            out.append(x)\n    return out"
        counter={"decision":"counterexample","args_json":"[[8,8]]","expected_json":"[8]"}
        model=Fake([plan(),qa([[9,9,2]],[9,2]),dev(flawed),counter,
                   {"action":"repair","reason":"Fix verified counterexample"},{"diagnosis":"duplicate not removed","repair_hint":"Remove special branch"},
                   dev(UNIQUE),review()])
        r,_=Team(model).run(t)
        self.assertTrue(r["solved"]);self.assertEqual(len(r["review_cases"]),1)
        self.assertEqual(len(r["attempts"]),2);self.assertEqual(r["review_cases"][0]["args"],[[8,8]])
    def test_wrong_reviewer_test_is_discarded_not_mislabeled(self):
        t=CATALOG["unique"]
        bad={"decision":"counterexample","args_json":"[[8,8]]","expected_json":"[8,8]"}
        r,_=Team(Fake([plan(),qa([[9,9,2]],[9,2]),dev(UNIQUE),bad])).run(t)
        self.assertTrue(r["solved"]);self.assertEqual(r["review"]["status"],"unverified_advisory")
        self.assertEqual(r["review_cases"],[])
    def test_manifest_tamper(self):
        m=Fake([dev(UNIQUE)])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);d,r=research(CATALOG["unique"],mode="single",root=root,llm=m)
            verify(root,d.name);(d/"patch.diff").write_text("tamper")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):verify(root,d.name)
    def test_verify_reject_path_traversal(self):
        with self.assertRaises(ValueError):verify(Path("."),"../secret")
    def test_custom_hidden_cases_never_in_prompts(self):
        t=custom_ticket("Add","add",["a","b"],"Return sum","def add(a,b):\n    return a-b",
            '[{"args":[1,2],"expected":3},{"args":[2,2],"expected":4}]',
            '[{"args":[12345,67890],"expected":80235},{"args":[5,6],"expected":11},{"args":[0,9],"expected":9}]')
        m=Fake([plan(),qa([3,4],7),dev("def add(a,b):\n    return a+b"),review()])
        r,_=Team(m).run(t);self.assertTrue(r["solved"])
        self.assertEqual(r["qa_cases"],[]) # No independent oracle for custom tasks.
        self.assertNotIn("12345",json.dumps(m.payloads));self.assertNotIn("67890",json.dumps(m.payloads))
    def test_custom_reject_overlap(self):
        with self.assertRaisesRegex(ValueError,"overlap"):
            custom_ticket("Add","add",["a","b"],"Return sum","def add(a,b):\n    return a-b",
                '[{"args":[1,2],"expected":3},{"args":[2,2],"expected":4}]',
                '[{"args":[1,2],"expected":3},{"args":[5,6],"expected":11},{"args":[0,9],"expected":9}]')
    def test_original_tickets_fail_at_least_one_public(self):
        for t in CATALOG.values():
            with self.subTest(t=t.id):
                r=grade(t,t.original,t.public);self.assertLess(r["passed"],r["total"])

if __name__=="__main__":unittest.main()



