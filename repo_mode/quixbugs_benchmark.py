"""Bounded external QuixBugs research benchmark; upstream data stays private/ignored.
Only published buggy code and public examples enter model prompts. Official
reference implementations are tested in the isolated container, never shown
to agents. The chosen six non-graph algorithms are frozen before model runs.
"""
from __future__ import annotations
import argparse,hashlib,json,re,subprocess,time,uuid
from pathlib import Path
from .local_integration import PROJECT,RUNS,IMAGE,MODEL_NAMES,MODEL_HASHES,model_session,Adapter
from .repo_team import DockerRunner,Snapshot,run_filewise,save_report,test_score,digest

UPSTREAM=PROJECT/"external_benchmarks"/"QuixBugs"
REVISION="4257f44b0ff1181dedaedee6a447e133219fcebf"
TASKS={
 "find_first_in_sorted":"Return the index of the first occurrence of x in a sorted array, or -1 if no occurrence. Preserve the existing function signature.",
 "gcd":"Return greatest common divisor of two nonnegative integers; preserve signature and handle a zero argument.",
 "get_factors":"Return the prime factors of a positive integer in nondecreasing order, including multiplicity; for 1 return the empty list.",
 "lis":"Return the length of the strictly increasing longest subsequence; return 0 for an empty array.",
 "max_sublist_sum":"Return the maximum sum of a contiguous sublist, allowing an empty sublist with sum zero.",
 "quicksort":"Return all input integer elements sorted in nondecreasing order, preserving duplicate occurrences."
}
def load_source(folder:Path,name:str,correct=False)->str:
    part="correct_python_programs" if correct else "python_programs"
    return (folder/part/(name+".py")).read_bytes().decode("utf-8").replace("\r\n","\n")
def load_cases(folder:Path,name:str)->list:
    rows=[json.loads(line) for line in (folder/"json_testcases"/(name+".json")).read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows)<5 or any(not isinstance(row,list) or len(row)!=2 or not isinstance(row[0],list) for row in rows):
        raise ValueError("Unsupported upstream test data")
    return rows
def test_source(name,cases,indexes):
    if name not in TASKS:raise ValueError("Unknown fixture")
    lines=["import signal, unittest",f"from {name} import {name}","class TestPublishedCases(unittest.TestCase):",
           "    def setUp(self):","        def expired(signum, frame): raise TimeoutError('Per-case time limit')",
           "        signal.signal(signal.SIGALRM, expired)","        signal.alarm(2)",
           "    def tearDown(self):","        signal.alarm(0)"]
    for i in indexes:
        args,expected=cases[i]
        arg=", ".join(repr(a) for a in args)
        lines +=[f"    def test_case_{i:03d}(self):",f"        self.assertEqual({name}({arg}), {expected!r})"]
    return "\n".join(lines)+"\n"
def failing_indexes(detail):
    return sorted({int(x) for x in re.findall(r"(?:FAIL: |ERROR: )test_case_(\d+)|test_case_(\d+)\s+\([^)]*\) \.\.\. (?:FAIL|ERROR)",detail) for x in x if x})
def split_indexes(size,failures):
    # Use the lowest-index published failing case, then the lowest available
    # additional published indices, independent of model repair results.
    if not failures:raise ValueError("Cannot identify a failing upstream case")
    public=sorted([failures[0]]+[n for n in range(size) if n!=failures[0]][:2])
    hidden=[n for n in range(size) if n not in public]
    if len(hidden)<2:raise ValueError("Insufficient hidden cases")
    return public,hidden
def fixture(name,source,tests):
    return {name+".py":source,"tests/test_published.py":tests}
class CountedRunner:
    def __init__(self,runner):self.runner=runner;self.calls=0
    def __call__(self,files):
        self.calls+=1;return self.runner(files)
def preflight(runner,folder):
    ready=[]; results=[]
    for name,task in TASKS.items():
        cases=load_cases(folder,name);bug=load_source(folder,name);ref=load_source(folder,name,correct=True)
        full=test_source(name,cases,list(range(len(cases))))
        faulty=runner(fixture(name,bug,full));correct=runner(fixture(name,ref,full))
        item={"fixture":name,"total":len(cases),"buggy_status":faulty.status,"buggy_passed":test_score(faulty),"reference_status":correct.status,"reference_passed":test_score(correct)}
        if faulty.status!="fail" or correct.status!="pass" or test_score(correct)!=len(cases):
            item["eligible"]=False;item["reason"]="Published buggy/reference baseline did not validate"
        else:
            fi=failing_indexes(faulty.detail)
            if not fi:
                # If output truncation obscured the failure, isolate cases in published order.
                for i in range(len(cases)):
                    out=runner(fixture(name,bug,test_source(name,cases,[i])))
                    if out.status=="fail":fi=[i];break
            if not fi:item["eligible"]=False;item["reason"]="No identifiable failing case"
            else:
                pi,hi=split_indexes(len(cases),fi)
                public=test_source(name,cases,pi);hidden=test_source(name,cases,hi)
                if runner(fixture(name,bug,public)).status!="fail":item["eligible"]=False;item["reason"]="Public subset was not defective"
                else:
                    item.update({"eligible":True,"public_indices":pi,"heldout_indices":hi,"buggy_sha256":digest(bug.encode()),"testcases_sha256":digest((folder/"json_testcases"/(name+".json")).read_bytes())})
                    ready.append((name,task,bug,public,hidden,item))
        results.append(item);print("PREFLIGHT",json.dumps(item),flush=True)
    return ready,results
def compare(folder=UPSTREAM,attempts=2,model_choice="4b",output=RUNS):
    rev=subprocess.check_output(["git","-C",str(folder),"rev-parse","HEAD"],text=True).strip()
    if rev!=REVISION:raise RuntimeError("Unexpected upstream revision; use pinned checkout")
    # Verify baseline in trusted container before any model inference.
    runner=DockerRunner(IMAGE);ready,pre=preflight(runner,folder)
    output.mkdir(parents=True,exist_ok=True)
    summary_path=output/("quixbugs-comparison-"+uuid.uuid4().hex+".json")
    summary={"benchmark":"QuixBugs subset","revision":REVISION,"url":"https://github.com/jkoppel/QuixBugs","preflight":pre,"model":MODEL_NAMES[model_choice],"model_sha256":MODEL_HASHES[model_choice],"attempts":attempts,
      "protocol":"Both modes have identical per-file developer rounds and deterministic mutation budget. Team also has manager, QA, debugger, reviewer calls; not compute-matched. Heldout scored after candidate freeze.","rows":[],"complete":False}
    def checkpoint():
        tmp=summary_path.with_suffix(".tmp");tmp.write_text(json.dumps(summary,indent=2),encoding="utf-8");tmp.replace(summary_path)
    checkpoint()
    choice,session=model_session(model_choice)
    with session as coder:
        for name,task,bug,public,hidden,info in ready:
            base=fixture(name,bug,public);snap=Snapshot(REVISION+"-"+name,base,())
            for team in (False,True):
                counted=CountedRunner(runner);start=time.monotonic()
                report=run_filewise(snap,task,Adapter(coder),counted,team=team,max_attempts=attempts,iterative_baseline=not team)
                frozen={**base,**report["changes"]}
                before=counted.calls
                held=counted({name+".py":frozen[name+".py"],"tests/test_published.py":hidden}) if report["status"]!="blocked" else None
                report.update({"fixture":name,"mode":"team" if team else "iterative_developer","model":MODEL_NAMES[choice],"model_sha256":MODEL_HASHES[choice],"independent_result":held.__dict__ if held else None,"benchmark":"quixbugs","benchmark_revision":REVISION,"public_indices":info["public_indices"],"heldout_indices":info["heldout_indices"],"public_runner_calls":before})
                saved=save_report(output,report)
                row={"fixture":name,"mode":report["mode"],"public":report["status"],"heldout":held.status if held else "blocked","heldout_passed":test_score(held) if held else None,"heldout_total":len(info["heldout_indices"]),"solved":report["status"]=="pass" and held is not None and held.status=="pass","model_calls":report["calls"],"mutation_trials":report.get("mutation_trials",0),"public_runner_calls":before,"seconds":round(time.monotonic()-start,2),"patch_verified":report.get("patch_verified"),"report":saved.name}
                summary["rows"].append(row);checkpoint();print("RESULT",json.dumps(row),flush=True)
    summary["complete"]=True;checkpoint();print("SUMMARY",summary_path,flush=True)
    return summary
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--attempts",type=int,choices=[1,2,3],default=2);p.add_argument("--model",choices=["1.5b","4b"],default="4b");p.add_argument("--source",type=Path,default=UPSTREAM)
    a=p.parse_args();compare(a.source,attempts=a.attempts,model_choice=a.model)
if __name__=="__main__":main()
