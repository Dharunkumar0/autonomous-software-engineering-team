"""Compare team vs one-shot baseline on frozen educational challenge tickets.
The bracket ticket was used during development and is excluded from this comparison.
"""
import argparse,json,uuid
from pathlib import Path
from local_coder import LocalCoder
from agent_team import ROOT,RUNS,research
from tickets import CATALOG

def main():
    p=argparse.ArgumentParser();p.add_argument("--ids",nargs="+",choices=list(CATALOG),
        default=[t.id for t in CATALOG.values() if t.group=="challenge" and t.id!="brackets"])
    a=p.parse_args();rows=[]
    with LocalCoder() as llm:
        for tid in a.ids:
            for mode in ("single","team"):
                print("\nBENCHMARK",tid,mode,flush=True)
                d,r=research(CATALOG[tid],mode=mode,progress=lambda e:print(e["role"]+": "+e["message"],flush=True),llm=llm)
                row={"ticket":tid,"mode":mode,"run_id":d.name,"solved":r["solved"],
                     "public_passed":r["final_public"]["passed"],"public_total":r["final_public"]["total"],
                     "heldout_passed":r["heldout"]["passed"],"heldout_total":r["heldout"]["total"],
                     "agent_calls":r["agent_calls"],"seconds":r["seconds"],"qa_cases":len(r["qa_cases"]),
                     "review_accepted":r["review_accepted"],"attempts":len(r["attempts"])}
                rows.append(row);print("RESULT",json.dumps(row),flush=True)
    summary={}
    for mode in ("single","team"):
        subset=[r for r in rows if r["mode"]==mode]
        summary[mode]={"tickets":len(subset),"solved":sum(r["solved"] for r in subset),
            "heldout_passed":sum(r["heldout_passed"] for r in subset),"heldout_total":sum(r["heldout_total"] for r in subset),
            "model_calls":sum(r["agent_calls"] for r in subset),"seconds":round(sum(r["seconds"] for r in subset),3)}
    result={"type":"educational comparison, same frozen held-out cases across workflows","results":rows,"summary":summary,
            "caveat":"Team mode uses more model calls and QA/review; this is not compute-matched or general coding performance."}
    f=ROOT/("benchmark_summary_"+uuid.uuid4().hex+".json")
    with f.open("x",encoding="utf-8") as out:json.dump(result,out,indent=2)
    print("SUMMARY",json.dumps(summary),"\nREPORT",f.name,flush=True)
if __name__=="__main__":main()

