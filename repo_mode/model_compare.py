"""Paired model comparison: identical new educational multi-file tasks and budgets."""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
from .local_integration import model_session,MODEL_NAMES,MODEL_HASHES,Adapter,IMAGE,RUNS
from .repo_team import Snapshot, DockerRunner, run_filewise, protected, save_report, test_score
TASKS=[
 ("shipping-threshold","Repair shipping and receipt calculations. Shipping is 0 when subtotal is at least 5000 cents, otherwise 500 cents. Receipt total is subtotal plus shipping. Preserve helper use.",
  {"shipping.py":"def shipping(subtotal):\n    return 0 if subtotal > 5000 else 500\n",
   "receipt.py":"from shipping import shipping\ndef total(subtotal):\n    return subtotal-shipping(subtotal)\n"},
  "from shipping import shipping\nfrom receipt import total\nclass Public(unittest.TestCase):\n def test_boundary(self):self.assertEqual(shipping(5000),0)\n def test_fee(self):self.assertEqual(total(2000),2500)\n",
  "from shipping import shipping\nfrom receipt import total\nclass Hidden(unittest.TestCase):\n def test_low(self):self.assertEqual(shipping(0),500)\n def test_above(self):self.assertEqual(total(10000),10000)\n def test_boundary(self):self.assertEqual(total(5000),5000)\n def test_just_below(self):self.assertEqual(total(4999),5499)\n"),
 ("catalog-slugs","Repair slug and unique_slugs. slug: lowercase the string, split on whitespace, join nonempty words with hyphens. Punctuation is unchanged. unique_slugs: return nonempty normalized slugs in first-seen order, with no duplicates.",
  {"slug.py":"def slug(text):\n    return text.strip().replace(' ','-')\n",
   "catalog.py":"from slug import slug\ndef unique_slugs(values):\n    return sorted(set(slug(v) for v in values))\n"},
  "from slug import slug\nfrom catalog import unique_slugs\nclass Public(unittest.TestCase):\n def test_normalize(self):self.assertEqual(slug(' Red  Dress '),'red-dress')\n def test_unique(self):self.assertEqual(unique_slugs([' Z ','A','z',' ']),['z','a'])\n",
  "from slug import slug\nfrom catalog import unique_slugs\nclass Hidden(unittest.TestCase):\n def test_tab(self):self.assertEqual(slug('A\\tB'),'a-b')\n def test_punctuation(self):self.assertEqual(slug(' C++ '),'c++')\n def test_empty(self):self.assertEqual(unique_slugs([' ','']),[])\n def test_first_seen(self):self.assertEqual(unique_slugs(['Beta','alpha','BETA','ALPHA']),['beta','alpha'])\n"),
 ("bounded-average","Repair clamp and average. clamp(value, lo, hi) returns the input bounded inclusively between lo and hi; raise ValueError if lo > hi. average(values, lo, hi) clamps each value, returns its arithmetic mean rounded to 2 decimals, and returns 0.0 for empty input with valid bounds.",
  {"bounds.py":"def clamp(value,lo,hi):\n    return max(lo,value)\n",
   "aggregate.py":"from bounds import clamp\ndef average(values,lo,hi):\n    return sum(clamp(v,lo,hi) for v in values)//(len(values)+1)\n"},
  "from bounds import clamp\nfrom aggregate import average\nclass Public(unittest.TestCase):\n def test_high(self):self.assertEqual(clamp(12,0,10),10)\n def test_mean(self):self.assertEqual(average([1,2,3],0,5),2.0)\n",
  "from bounds import clamp\nfrom aggregate import average\nclass Hidden(unittest.TestCase):\n def test_bad_bounds(self):\n  with self.assertRaises(ValueError):clamp(5,9,2)\n def test_empty(self):self.assertEqual(average([],0,5),0.0)\n def test_clamped(self):self.assertEqual(average([-9,6,12],0,10),5.33)\n def test_fraction(self):self.assertEqual(average([1,2],0,10),1.5)\n")
]

def run_comparison(models,output=RUNS,attempts=2):
    runner=DockerRunner(IMAGE);rows=[]
    for model_choice in models:
        choice,session=model_session(model_choice)
        with session as coder:
            for name,task,base,public,hidden in TASKS:
                adapter=Adapter(coder)
                snapshot_files={**base,"tests/test_public.py":"import unittest\n"+public}
                snap=Snapshot("model-compare-"+name,snapshot_files,())
                start=time.monotonic()
                report=run_filewise(snap,task,adapter,runner,team=True,max_attempts=attempts)
                frozen={**snap.files,**report["changes"]}
                heldout=runner({**{k:v for k,v in frozen.items() if not protected(k)},
                    "tests/test_hidden.py":"import unittest\n"+hidden}) if report["status"]!="blocked" else None
                report.update({"fixture":name,"mode":"team","model":MODEL_NAMES[choice],"model_sha256":MODEL_HASHES[choice],
                    "independent_result":heldout.__dict__ if heldout else None,"comparison":"paired-model-v1","attempt_budget":attempts})
                path=save_report(output,report)
                row={"model":choice,"fixture":name,"public":report["status"],"heldout":heldout.status if heldout else "blocked",
                    "hidden_passed":test_score(heldout) if heldout else None,"hidden_total":4,
                    "solved":report["status"]=="pass" and heldout is not None and heldout.status=="pass",
                    "model_calls":report["calls"],"mutation_trials":report.get("mutation_trials",0),
                    "seconds":round(time.monotonic()-start,2),"report":path.name}
                rows.append(row);print(json.dumps(row),flush=True)
    return rows
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--models",nargs="+",choices=["1.5b","4b"],default=["1.5b","4b"])
    parser.add_argument("--attempts",type=int,choices=[1,2,3],default=2)
    a=parser.parse_args()
    rows=run_comparison(a.models,attempts=a.attempts)
    out=RUNS/("model-comparison-"+str(int(time.time()))+".json")
    out.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print("Summary:",out,flush=True)
if __name__=="__main__":main()
