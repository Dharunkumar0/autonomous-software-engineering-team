"""Create built-in educational Git repositories without overwriting any files.
The project source can be cloned or copied without generated repo_examples/.
"""
from __future__ import annotations
import subprocess,tempfile,os
from pathlib import Path
from repo_mode.benchmark_repo import TASKS
from repo_mode.showcase import SHOWCASE
ROOT=Path(__file__).resolve().parent
EXAMPLES=ROOT/"repo_examples"
DEFINITIONS={t[0]:t for t in [SHOWCASE,*TASKS]}

def execute_git(path,*args):
    return subprocess.run(["git","-C",str(path),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
def ensure_example(name,root=EXAMPLES):
    if name not in DEFINITIONS:raise ValueError("Unknown demo repository")
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True)
    target=root/name
    if target.exists():
        # Existing demos may contain user's changes; do not overwrite or reset.
        if not target.is_dir() or not (target/".git").is_dir():raise RuntimeError("Demo path exists but is not the generated Git repository")
        execute_git(target,"rev-parse","--verify","HEAD")
        return target
    _,_,files,public,_=DEFINITIONS[name]
    with tempfile.TemporaryDirectory(prefix=".demo-",dir=root) as tmp:
        work=Path(tmp)
        for rel,content in {**files,"tests/test_public.py":"import unittest\n"+public}.items():
            path=work/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content.encode("utf-8"))
        execute_git(work,"init","-q")
        execute_git(work,"config","user.name","Local educational demo")
        execute_git(work,"config","user.email","demo@example.invalid")
        execute_git(work,"config","core.autocrlf","false")
        execute_git(work,"add",".")
        execute_git(work,"commit","-qm","Initial buggy demo")
        if target.exists():raise RuntimeError("Concurrent attempt created the demo; no overwrite")
        os.replace(work,target)
    return target
if __name__=="__main__":
    for name in DEFINITIONS:print(ensure_example(name))
