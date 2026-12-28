"""Held-out evaluation for three authored multi-file Python repositories.
No hidden tests are sent to the agents. Requires approved digest-pinned
local Docker image and a local model endpoint; no model or Docker fallback.
"""
from __future__ import annotations
import argparse, json, tempfile
from pathlib import Path
from .repo_team import Snapshot, LocalModel, DockerRunner, run, save_report, protected, test_score
import os
TASKS=[
 ("invoice", "Fix discounts and invoice totals. Percent is 0–100, floor the discount amount and tax to integer cents, and apply discounts before tax.",
  {"discount.py":"def discount(cents, pct):\n    return cents - pct\n",
   "invoice.py":"from discount import discount\ndef total(cents, pct, tax):\n    return discount(cents, pct) + cents * tax // 100\n"},
  "from invoice import total\nfrom discount import discount\nclass TestCases(unittest.TestCase):\n    def test_discount(self): self.assertEqual(discount(1000,10),900)\n    def test_invoice(self): self.assertEqual(total(1000,10,20),1080)\n",
  "from invoice import total\nfrom discount import discount\nclass Hidden(unittest.TestCase):\n    def test_full(self): self.assertEqual(total(900,100,20),0)\n    def test_zero(self): self.assertEqual(total(600,0,15),690)\n    def test_rounding(self): self.assertEqual(discount(101,10),91)\n"),
 ("inventory", "Fix reserve and available quantities. Reserving should reject negative amounts or amounts over stock; available stock must subtract reservations once.",
  {"stock.py":"def reserve(stock, amount):\n    return stock - amount\n",
   "availability.py":"from stock import reserve\ndef available(stock, reservations):\n    total=stock\n    for n in reservations:\n        total=reserve(total,n)\n    return total - sum(reservations)\n"},
  "from stock import reserve\nfrom availability import available\nclass TestCases(unittest.TestCase):\n    def test_invalid(self):\n        with self.assertRaises(ValueError): reserve(2,3)\n    def test_available(self): self.assertEqual(available(10,[2,3]),5)\n",
  "from stock import reserve\nfrom availability import available\nclass Hidden(unittest.TestCase):\n    def test_negative(self):\n        with self.assertRaises(ValueError): reserve(2,-1)\n    def test_zero(self): self.assertEqual(available(7,[]),7)\n    def test_over(self):\n        with self.assertRaises(ValueError): available(5,[3,3])\n"),
 ("grades","Fix grade normalization and reporting. Clamp each score to 0–100 before calculating integer floor mean. Empty report returns zero.",
  {"normalize.py":"def normalize(score):\n    return max(0,score)\n",
   "report.py":"from normalize import normalize\ndef mean(scores):\n    return sum(normalize(n) for n in scores)//(len(scores)+1)\n"},
  "from normalize import normalize\nfrom report import mean\nclass TestCases(unittest.TestCase):\n    def test_max(self): self.assertEqual(normalize(121),100)\n    def test_mean(self): self.assertEqual(mean([60,80]),70)\n",
  "from normalize import normalize\nfrom report import mean\nclass Hidden(unittest.TestCase):\n    def test_empty(self): self.assertEqual(mean([]),0)\n    def test_bounds(self): self.assertEqual(mean([-20,120]),50)\n    def test_floor(self): self.assertEqual(mean([1,2]),1)\n")
]
def evaluation(model, runner, output:Path,workflow=run,tasks=TASKS,model_id=None):
    rows=[]
    for name,task,base,public,hidden in tasks:
        baseline={**base,"tests/test_public.py":"import unittest\n"+public}
        snap=Snapshot("authored-fixture-"+name,baseline,())
        for team in (False,True):
            if hasattr(model,"reset"): model.reset()
            report=workflow(snap,task,model,runner,team=team)
            # Freeze source before held-out execution; no additional agent calls.
            frozen={**baseline,**report["changes"]}
            held={"tests/test_hidden.py":"import unittest\n"+hidden}
            held_snapshot={k:v for k,v in frozen.items() if not protected(k)}
            result=runner({**held_snapshot,**held}) if report["status"]!="blocked" else None
            report["independent_result"]=result.__dict__ if result else None
            report["fixture"]=name;report["mode"]="team" if team else "single";report["model"]=model_id or "unspecified"
            saved=save_report(output,report)
            rows.append({"fixture":name,"mode":report["mode"],"public_status":report["status"],"heldout_status":result.status if result else "not_run","heldout_passed":test_score(result) if result else None,"solved":report["status"]=="pass" and result is not None and result.status=="pass","calls":report["calls"],"report":saved.name})
    return rows
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image",required=True);p.add_argument("--port",type=int,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    runner=DockerRunner(a.image);model=LocalModel(a.port,os.environ.get("REPO_TEAM_TOKEN",""))
    rows=evaluation(model,runner,a.output);print(json.dumps(rows,indent=2))
if __name__=="__main__":main()
