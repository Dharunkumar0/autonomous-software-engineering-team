"""Streamlit repository-mode view (keeps original function mode unchanged)."""
from pathlib import Path
import json,subprocess
import streamlit as st
from .repo_team import snapshot, digest
from .local_integration import repair, IMAGE, RUNS, PROJECT, available_models, MODEL_NAMES
from .benchmark_repo import TASKS
from .showcase import SHOWCASE
from setup_examples import ensure_example

def render_repository():
    st.header("Repository-level repair")
    st.caption("Read a committed Git snapshot, repair multiple existing Python files and test in an isolated local container.")
    st.warning("Only trusted small standard-library Python repositories with unittest tests/ are supported. Review all patches; no edits are applied to your repository. Test success is not a correctness proof.")
    source=st.radio("Repository source",["Built-in educational repository","Your local Git repository"],horizontal=True)
    if source=="Built-in educational repository":
        names={item[0]:item[1] for item in [SHOWCASE,*TASKS]}
        name=st.selectbox("Demo repository",list(names),format_func=lambda n:n.title())
        try:repo=ensure_example(name)
        except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
            st.error("Cannot prepare demo: "+str(e));repo=None
        task=st.text_area("Repair request",names[name],height=90)
    else:
        raw=st.text_input("Local committed Git repository path")
        repo=Path(raw) if raw.strip() else None
        task=st.text_area("Repair request",height=100)
    mode=st.radio("Agent workflow",["Iterative developer baseline","Multi-agent team","Single developer baseline"],horizontal=True)
    st.caption("Recommended default: iterative developer, based on the external QuixBugs comparison. Team mode remains available for experimentation.")
    attempts=st.slider("Maximum repair attempts",1,3,2,disabled=mode.startswith("Single"))
    model_choice=st.selectbox("Local AI model",available_models(),format_func=lambda v:MODEL_NAMES[v])
    st.caption("Models run locally. Hosted Hugging Face option remains disabled; it requires paid compute and code disclosure authorization.")
    st.caption("Runner: local Docker, pinned Python image, no network, non-root user, read-only repository copy, resource limits.")
    consent=st.checkbox("I have reviewed this repository and authorize its tests to run inside the isolated local container.")
    if repo and st.button("Inspect committed files"):
        try:
            snap=snapshot(repo)
            st.write("Commit:",snap.commit)
            st.write(f"{len(snap.files)} accepted files; {len(snap.omitted)} omitted.")
            st.json(list(snap.files),expanded=False)
        except (OSError,ValueError,RuntimeError) as e:st.error(str(e))
    sig=(str(repo),task,mode,attempts,consent,model_choice)
    if st.session_state.get("repo_sig")!=sig:
        st.session_state["repo_sig"]=sig;st.session_state.pop("repo_report",None)
    if st.button("Run repository workflow",type="primary",disabled=not(repo and task.strip() and consent)):
        with st.status("Running local repository workflow",expanded=True) as status:
            try:
                path,report=repair(repo,task,team=mode.startswith("Multi"),attempts=attempts,model_choice=model_choice,iterative_baseline=mode.startswith("Iterative"))
                st.session_state["repo_report"]=(str(path),report)
                status.update(label="Workflow completed" if report["status"]=="pass" else "Workflow stopped or not accepted",state="complete" if report["status"]=="pass" else "error")
            except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
                st.error(str(e));status.update(label="Stopped safely",state="error")
    if "repo_report" in st.session_state:
        folder,report=st.session_state["repo_report"]
        folder=Path(folder)
        c1,c2,c3=st.columns(3)
        c1.metric("Outcome",report["status"].upper());c2.metric("Files proposed",len(report["changes"]));c3.metric("Agent calls",report["calls"])
        st.caption(f"Deterministic test-guided mutation trials: {report.get('mutation_trials',0)}")
        st.caption("Model: "+str(report.get("model","recorded local model")))
        st.caption("Snapshot: "+report["commit"])
        if report.get("patch_verified"):st.caption("Git patch round-trip verified on a disposable copy.")
        st.subheader("Agent timeline")
        for item in report["timeline"]:
            with st.expander(item["role"].title()):st.json(item)
        st.subheader("Baseline and final test evidence");st.json({"baseline":report["baseline"],"final":report.get("test_result")})
        if report["patch"]:
            st.subheader("Proposed Git patch");st.code(report["patch"],language="diff")
            st.download_button("Download patch",report["patch"].encode("utf-8"),"repository_patch.diff")
        st.caption("Reviewer advice is not independently verified.")
        if report.get("review_advisory"):st.write(report["review_advisory"])
        raw=(folder/"report.json").read_bytes();manifest=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
        if digest(raw)==manifest.get("report.json"):st.download_button("Download verified report",raw,"repository_report.json")
    st.divider()
    st.subheader("Local model comparison")
    try:
        preference=json.loads((PROJECT/"repo_model_preference.json").read_text(encoding="utf-8"))
        st.caption("Default chosen from the latest paired evaluation of two narrow, authored tasks; not a general SWE benchmark.")
        st.dataframe([{"model":MODEL_NAMES[name],"fully solved":r["solved"],"held-out":f"{r['heldout']}/{r['total']}"} for name,r in preference["results"].items()],hide_index=True)
    except (OSError,ValueError,KeyError,TypeError):st.caption("Model comparison pending.")
    st.subheader("External research benchmark")
    try:
        comparison=json.loads((PROJECT/"EXTERNAL_BENCHMARK_RESULTS.json").read_text(encoding="utf-8"))
        st.caption("QuixBugs: six published algorithm bugs, 37 held-out cases; equal developer rounds and mutation budget, additional team role calls. Not the full benchmark or a general software score.")
        st.dataframe([{"workflow":name,"tasks solved":f"{r['fully_solved']}/{r['tasks']}","held-out":f"{r['heldout_passed']}/{r['heldout_total']}","model calls":r["model_calls"]} for name,r in comparison["aggregates"].items()],hide_index=True)
        st.download_button("Download benchmark summary",json.dumps(comparison,indent=2).encode("utf-8"),"external_benchmark_results.json")
    except (OSError,ValueError,KeyError,TypeError):st.caption("External comparison not available.")
    st.subheader("Saved repository experiments")
    rows=[]
    if RUNS.is_dir():
        for file in sorted(RUNS.glob("run-*/report.json"),key=lambda p:p.stat().st_mtime,reverse=True)[:40]:
            try:
                data=file.read_bytes();m=json.loads((file.parent/"manifest.json").read_text(encoding="utf-8"));r=json.loads(data)
                if digest(data)!=m["report.json"]:continue
                rows.append({"run":file.parent.name[:15],"fixture":r.get("fixture","user repository"),"mode":r.get("mode","custom"),"model":r.get("model","earlier local model"),"public":r["status"],"held-out":(r.get("independent_result") or {}).get("status","not run"),"calls":r["calls"]})
            except (OSError,ValueError,KeyError,TypeError):continue
    if rows:st.dataframe(rows,hide_index=True)
    else:st.caption("No repository experiments yet.")
