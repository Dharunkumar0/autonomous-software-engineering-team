"""Local educational multi-agent software engineering workbench."""
from pathlib import Path
import hashlib,json
import pandas as pd
import streamlit as st
from tickets import CATALOG,custom_ticket
from agent_team import ROOT,RUNS,research,verify,grade

st.set_page_config(page_title="Autonomous Software Engineering Team",page_icon="🤖",layout="wide")
st.title("Autonomous Software Engineering Team")
st.caption("Manager • Developer • QA • Debugger • Reviewer • Controlled execution")
st.info("A local team of specialist AI roles repairs bounded Python functions. It creates reviewable source patches, not arbitrary native-code execution, and runs independent tests before accepting a candidate.")

def render(rid,report):
    data,verified=verify(RUNS,rid)
    st.subheader(f"Experiment outcome: {report['title']}")
    st.caption("Run "+rid+" | "+report["mode"]+" workflow")
    if report["solved"]:st.success("All public and held-out tests passed; the configured approval gate accepted the solution.")
    else:st.warning("Not accepted. A test, code policy, or reviewer gate remains unsatisfied.")
    a,b,c,d=st.columns(4)
    a.metric("Original public",f"{report['original_public']['passed']}/{report['original_public']['total']}")
    b.metric("Final public",f"{report['final_public']['passed']}/{report['final_public']['total']}")
    c.metric("Held-out",f"{report['heldout']['passed']}/{report['heldout']['total']}")
    d.metric("Model calls",report["agent_calls"])
    st.caption(f"Time {report['seconds']:.2f} s. Held-out cases are scored only after freezing; repeated ticket runs are development comparisons.")
    st.subheader("Agent activity")
    events=pd.DataFrame(report["events"])
    st.dataframe(events[["step","role","kind","message"]],hide_index=True,width="stretch")
    st.subheader("Attempt-by-attempt test results")
    rows=[]
    for attempt in report["attempts"]:
        result=attempt["public_result"]
        rows.append({"attempt":attempt["attempt"],"valid code":result["valid_code"],"passed":result["passed"],"total":result["total"],
                     "policy issue":result.get("policy_error","")})
    st.dataframe(pd.DataFrame(rows),hide_index=True,width="stretch")
    for attempt in report["attempts"]:
        with st.expander("Public test details - attempt "+str(attempt["attempt"])):
            st.json(attempt["public_result"])
    if report["qa_cases"]:
        with st.expander("Independently verified QA agent tests"):st.json(report["qa_cases"])
    if report["review"]:
        st.write("Reviewer gate:",report["review"]["decision"]);st.text(report["review"]["issue"])
        st.caption("Review status: "+report["review"].get("status","historical v1 review"))
    if report.get("review_cases"):
        with st.expander("Independently verified reviewer cases"):st.json(report["review_cases"])
    st.subheader("Proposed patch")
    if (data/"candidate.py.txt").is_file():
        st.code((data/"candidate.py.txt").read_text(encoding="utf-8"),language="python")
        with st.expander("Compare original and candidate"):
            st.code((data/"patch.diff").read_text(encoding="utf-8"),language="diff")
        st.caption("Candidate is exported as text for human review. Nothing is applied to other repositories or executed as native Python.")
        st.download_button("Download candidate source", (data/"candidate.py.txt").read_bytes(),file_name="candidate.py.txt")
        st.download_button("Download unified patch", (data/"patch.diff").read_bytes(),file_name="patch.diff")
    else:st.warning("No policy-valid code proposal is available for export.")
    st.download_button("Download JSON audit report",(data/"report.json").read_bytes(),file_name="engineering_report.json")
    st.download_button("Download Markdown summary",(data/"report.md").read_bytes(),file_name="engineering_report.md")
    st.caption("Saved artifact hashes checked successfully. Hashes are integrity checks, not signatures.")
    with st.expander("Scope and limitations"):st.json(report["limits"])

workspace=st.sidebar.radio("Workspace",["New repair task","Repository repair","Run history","Benchmark results"])
if workspace=="Repository repair":
    from repo_mode.dashboard import render_repository
    render_repository()
    st.stop()
if workspace=="Run history":
    runs=[]
    if RUNS.is_dir():
        for d in sorted(RUNS.iterdir(),key=lambda p:p.stat().st_mtime,reverse=True)[:100]:
            if not d.is_dir():continue
            try:_,r=verify(RUNS,d.name);runs.append((d.name,r))
            except (OSError,ValueError,TypeError,KeyError):continue
    if not runs:st.info("No verified saved runs yet.")
    else:
        reports=dict(runs)
        st.dataframe(pd.DataFrame([{"run":i[:10],"ticket":r["title"],"mode":r["mode"],"status":r["status"],
                                    "held-out":str(r["heldout"]["passed"])+"/"+str(r["heldout"]["total"])} for i,r in runs]),hide_index=True,width="stretch")
        rid=st.selectbox("Inspect run",list(reports),format_func=lambda i:i[:10]+" | "+reports[i]["title"]+" | "+reports[i]["mode"])
        render(rid,reports[rid])
    st.stop()
if workspace=="Benchmark results":
    options=sorted(ROOT.glob("benchmark_summary_*.json"),key=lambda p:p.stat().st_mtime,reverse=True)
    if not options:st.info("No benchmark summary saved. Run the benchmark CLI to compare both workflows.")
    else:
        file=st.selectbox("Benchmark",options,format_func=lambda p:p.name)
        try:
            if file.stat().st_size>2_000_000:raise ValueError("Summary too large")
            r=json.loads(file.read_text(encoding="utf-8"))
            st.dataframe(pd.DataFrame(r["results"]),hide_index=True,width="stretch")
            st.json(r["summary"])
            st.caption("Original educational tasks; same frozen held-out tests for comparison. Team mode has a larger call budget. This is not a general code-agent benchmark.")
            st.download_button("Download benchmark",file.read_bytes(),file_name=file.name)
        except (OSError,ValueError,KeyError) as e:st.error(str(e))
    st.stop()

mode=st.sidebar.radio("Execution mode",["Multi-agent team","Single developer baseline"])
mode_key="team" if mode=="Multi-agent team" else "single"
attempts=st.sidebar.slider("Maximum developer attempts",1,3,3,disabled=mode_key=="single")
source=st.radio("Task source",["Built-in repair ticket","Custom pure Python function"],horizontal=True)
ticket=None;confirmed=True
if source=="Built-in repair ticket":
    tid=st.selectbox("Choose a software repair ticket",list(CATALOG),format_func=lambda k:CATALOG[k].title)
    ticket=CATALOG[tid]
else:
    st.caption("Paste one pure function, a clear requirement and your test cases in JSON. The custom ticket has no trusted reference oracle; generated QA cases will not be treated as verified tests.")
    title=st.text_input("Ticket title","Fix a function")
    function=st.text_input("Function name","add")
    params=st.text_input("Parameter names (comma separated)","a,b")
    requirement=st.text_area("Requirement","Return the sum of two integers.")
    original=st.text_area("Existing code","def add(a,b):\n    return a-b\n",height=170)
    pub=st.text_area("Public tests (JSON)","[{\"args\":[1,2],\"expected\":3},{\"args\":[0,0],\"expected\":0}]")
    hidden=st.text_area("Held-out tests (JSON; not sent to agents)","[{\"args\":[4,5],\"expected\":9},{\"args\":[-3,1],\"expected\":-2},{\"args\":[0,7],\"expected\":7}]")
    confirmed=st.checkbox("I have rights to this code and understand only bounded functions are supported.")
    try:ticket=custom_ticket(title,function,[p.strip() for p in params.split(",") if p.strip()],requirement,original,pub,hidden)
    except (ValueError,TypeError) as e:st.error(str(e))
if ticket:
    st.subheader(ticket.title)
    st.write(ticket.spec)
    l,r=st.columns(2)
    l.markdown("**Existing buggy code**");l.code(ticket.original,language="python")
    r.markdown("**Public acceptance tests**");r.json([x.as_dict() for x in ticket.public],expanded=False)
    st.caption(f"{len(ticket.public)} public cases and {len(ticket.heldout)} held-out cases. The latter are never included in agent prompts.")
signature=json.dumps({"ticket":ticket.prompt() if ticket else None,"heldout":[c.as_dict() for c in ticket.heldout] if ticket else None,
                      "mode":mode_key,"attempts":attempts,"confirmed":confirmed},sort_keys=True)
if st.session_state.get("team_signature")!=signature:
    st.session_state["team_signature"]=signature;st.session_state.pop("team_result",None)
if st.button("Run selected workflow",type="primary",disabled=ticket is None or not confirmed):
    st.session_state.pop("team_result",None)
    with st.status("Local agent workflow running",expanded=True) as status:
        try:
            path,report=research(ticket,mode=mode_key,max_attempts=attempts,progress=lambda e:st.text(e["role"]+": "+e["message"]))
            st.session_state["team_result"]=(path.name,report)
            status.update(label="Experiment saved",state="complete")
        except (OSError,RuntimeError,ValueError) as e:
            st.error(str(e));status.update(label="Experiment stopped safely",state="error")
if "team_result" in st.session_state:
    try:render(*st.session_state["team_result"])
    except (OSError,ValueError,TypeError,KeyError) as e:st.error(str(e))
else:
    st.subheader("How the team works")
    st.write("Manager delegates a strategy, QA proposes independently checked cases, Developer generates a candidate, the deterministic runner tests it, Debugger analyzes public failures, Reviewer checks passing code, and the evaluator scores held-out cases only after freezing the final candidate.")
    st.warning("The checkpoint is local and free to use. Small models can fail. Failed or unsafe source is never silently accepted.")


