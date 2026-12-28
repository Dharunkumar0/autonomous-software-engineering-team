"""Bounded deterministic test-guided arithmetic/condition mutation repair.
No hardcoded solutions or LLM calls. Mutations are tested only in Docker.
"""
from __future__ import annotations
import ast,copy
from .repo_team import protected,safe_path,Result,test_score,verify_patch_roundtrip

BINOPS=(ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod,ast.Div)
COMPS=(ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE)
def _replace(source,node,replacement):
    # AST offsets are UTF-8 byte offsets; preserve all other source bytes.
    lines=source.encode("utf-8").splitlines(keepends=True)
    start=sum(map(len,lines[:node.lineno-1]))+node.col_offset
    end=sum(map(len,lines[:node.end_lineno-1]))+node.end_col_offset
    raw=source.encode("utf-8")
    changed=(raw[:start]+("("+ast.unparse(replacement)+")").encode("utf-8")+raw[end:]).decode("utf-8")
    ast.parse(changed)
    return changed
def mutations(source):
    try:tree=ast.parse(source)
    except SyntaxError:return
    for node in ast.walk(tree):
        if isinstance(node,ast.BinOp):
            for typ in BINOPS:
                if isinstance(node.op,typ):continue
                changed=copy.deepcopy(node);changed.op=typ()
                yield _replace(source,node,changed),f"operator {type(node.op).__name__} -> {typ.__name__}"
        elif isinstance(node,ast.Compare) and len(node.ops)==1:
            # Try the adjacent inclusivity change before more disruptive
            # comparisons; this is a generic small-edit heuristic.
            adjacent={ast.Gt:ast.GtE,ast.GtE:ast.Gt,ast.Lt:ast.LtE,ast.LtE:ast.Lt,ast.Eq:ast.NotEq,ast.NotEq:ast.Eq}
            first=adjacent.get(type(node.ops[0]))
            for typ in ([first] if first else [])+[t for t in COMPS if t is not first]:
                if isinstance(node.ops[0],typ):continue
                changed=copy.deepcopy(node);changed.ops=[typ()]
                yield _replace(source,node,changed),f"comparison {type(node.ops[0]).__name__} -> {typ.__name__}"
def search(base,runner,baseline:Result,*,prior=None,budget=20):
    if not 1<=budget<=30:raise ValueError("Invalid mutation budget")
    candidate=dict(prior or {})
    if any(k not in base or not safe_path(k) or protected(k) or not k.endswith(".py") for k in candidate):raise ValueError("Unsafe prior repair")
    current=runner({**base,**candidate}) if candidate else baseline
    history=[];used=0
    if current.status in ("blocked","timeout"):return candidate,current,history,used
    if candidate and test_score(current)<=test_score(baseline):candidate={};current=baseline
    seen=set()
    for round_index in range(3):
        if current.status=="pass" or used>=budget:break
        improved=False
        for path in sorted(k for k in base if k.endswith(".py") and not protected(k) and safe_path(k) and len(base[k])<=3800)[:4]:
            src=candidate.get(path,base[path])
            for changed,label in mutations(src):
                key=(path,changed,tuple(sorted(candidate.items())))
                if key in seen:continue
                seen.add(key)
                proposal={**candidate,path:changed}
                result=runner({**base,**proposal});used+=1
                history.append({"role":"test_guided_search","file":path,"mutation":label,"status":result.status,"public_score":test_score(result)})
                if result.status in ("blocked","timeout"):return candidate,result,history,used
                if result.status=="pass" or test_score(result)>test_score(current):
                    candidate,current=proposal,result;improved=True;break
                if used>=budget:break
            if current.status=="pass" or used>=budget:break
        if not improved:break
    return {p:s for p,s in candidate.items() if s!=base[p]},current,history,used
