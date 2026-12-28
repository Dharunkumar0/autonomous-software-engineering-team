"""Small non-executing interpreter for a bounded Python-like function subset.

Generated source is parsed, NEVER passed to exec/eval, compiled for execution,
or launched as a process. This intentionally supports only simple pure functions,
not general Python or an operating-system security sandbox.
"""
from __future__ import annotations
import ast
import copy
import math
import operator
import re

MAX_SOURCE=8000
MAX_NODES=400
MAX_STEPS=20000
MAX_ITEMS=256
MAX_TEXT=2048
MAX_INT=10**12
MAX_DEPTH=12
NAME=re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,39}$")
BUILTINS={"len","range","enumerate","zip","sum","min","max","abs","round","sorted","reversed","list","tuple",
          "set","dict","str","int","float","bool","all","any"}
METHODS={list:{"append","extend","pop","remove","count","index","sort","reverse"},
         dict:{"get","items","keys","values","setdefault","pop"},
         set:{"add","discard","remove","union","intersection","difference"},
         str:{"lower","upper","strip","lstrip","rstrip","split","join","replace","startswith","endswith",
              "isdigit","isalnum","isalpha","isspace","count","find"}}
ALLOWED=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.Assign,ast.AugAssign,ast.If,
         ast.For,ast.While,ast.Break,ast.Continue,ast.Pass,ast.Expr,ast.Name,ast.Constant,ast.List,
         ast.Tuple,ast.Dict,ast.Set,ast.Subscript,ast.Slice,ast.Load,ast.Store,ast.BinOp,ast.UnaryOp,
         ast.BoolOp,ast.Compare,ast.IfExp,ast.Call,ast.Attribute,ast.keyword,ast.ListComp,ast.SetComp,
         ast.DictComp,ast.GeneratorExp,ast.comprehension,ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,
         ast.Mod,ast.Pow,ast.UAdd,ast.USub,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt,ast.LtE,
         ast.Gt,ast.GtE,ast.In,ast.NotIn,ast.Is,ast.IsNot)
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,
     ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod,ast.Pow:operator.pow}
CMP={ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.LtE:operator.le,
     ast.Gt:operator.gt,ast.GtE:operator.ge,ast.In:lambda a,b:a in b,ast.NotIn:lambda a,b:a not in b,
     ast.Is:operator.is_,ast.IsNot:operator.is_not}

class PolicyError(ValueError): pass
class BudgetError(PolicyError): pass
class _Return(Exception):
    def __init__(self,v): self.value=v
class _Break(Exception): pass
class _Continue(Exception): pass

def checked(v,depth=0,seen=None,budget=None):
    """Allow plain bounded values only, including intermediate container mutations."""
    budget=[10000,65536] if budget is None else budget
    budget[0]-=1
    if budget[0]<0 or depth>MAX_DEPTH: raise BudgetError("Value structural limit")
    t=type(v)
    if v is None or t is bool: return v
    if t is int:
        if abs(v)>MAX_INT: raise BudgetError("Integer magnitude limit")
        return v
    if t is float:
        if not math.isfinite(v) or abs(v)>MAX_INT: raise BudgetError("Nonfinite or oversized number")
        return v
    if t is str:
        budget[1]-=len(v)
        if len(v)>MAX_TEXT or budget[1]<0: raise BudgetError("String length limit")
        return v
    if t not in (list,tuple,dict,set): raise PolicyError("Unsupported value type")
    if len(v)>MAX_ITEMS: raise BudgetError("Container item limit")
    seen=set() if seen is None else seen
    if id(v) in seen: raise PolicyError("Cyclic data forbidden")
    seen.add(id(v))
    try:
        if t is dict:
            for k,x in v.items():
                if type(k) not in (int,str,bool,float) and k is not None: raise PolicyError("Unsupported dictionary key")
                checked(k,depth+1,seen,budget); checked(x,depth+1,seen,budget)
        else:
            for x in v: checked(x,depth+1,seen,budget)
    finally: seen.remove(id(v))
    return v

def validate(source,function_name,params):
    if not isinstance(source,str) or not 1<=len(source)<=MAX_SOURCE: raise PolicyError("Source size limit")
    if not NAME.fullmatch(function_name) or "__" in function_name or any(not NAME.fullmatch(p) or "__" in p for p in params):
        raise PolicyError("Invalid function signature")
    try: module=ast.parse(source,mode="exec")
    except (SyntaxError,ValueError,RecursionError) as e: raise PolicyError("Invalid Python syntax: "+str(e).splitlines()[0]) from e
    nodes=list(ast.walk(module))
    if len(nodes)>MAX_NODES: raise BudgetError("Syntax tree size limit")
    if len(module.body)!=1 or not isinstance(module.body[0],ast.FunctionDef): raise PolicyError("Exactly one function definition is permitted")
    f=module.body[0]; a=f.args
    if f.name!=function_name or [x.arg for x in a.args]!=list(params): raise PolicyError("Required function name/parameters must remain exact")
    if f.decorator_list or f.returns or getattr(f,"type_params",[]) or a.posonlyargs or a.vararg or a.kwarg or a.kwonlyargs or a.defaults or a.kw_defaults or any(x.annotation for x in a.args):
        raise PolicyError("Decorators, annotations and complex parameter forms are forbidden")
    if not any(isinstance(n,ast.Return) for n in nodes): raise PolicyError("Function must return a value")
    for n in nodes:
        if not isinstance(n,ALLOWED): raise PolicyError("Forbidden syntax: "+type(n).__name__)
        if isinstance(n,ast.FunctionDef) and n is not f: raise PolicyError("Nested functions forbidden")
        if isinstance(n,ast.Name) and (not NAME.fullmatch(n.id) or "__" in n.id): raise PolicyError("Forbidden identifier")
        if isinstance(n,ast.Attribute) and (n.attr.startswith("_") or not any(n.attr in m for m in METHODS.values())):
            raise PolicyError("Forbidden attribute: "+n.attr)
        if isinstance(n,ast.Call):
            if isinstance(n.func,ast.Name):
                if n.func.id not in BUILTINS: raise PolicyError("Forbidden call: "+n.func.id)
            elif not isinstance(n.func,ast.Attribute): raise PolicyError("Indirect calls forbidden")
            if any(kw.arg is None or kw.arg not in ("reverse","start") for kw in n.keywords):
                raise PolicyError("Unexpected keyword argument")
        if isinstance(n,ast.Constant): checked(n.value)
        if isinstance(n,ast.comprehension) and n.is_async: raise PolicyError("Async forbidden")
        if isinstance(n,ast.Dict) and any(k is None for k in n.keys): raise PolicyError("Dictionary unpacking forbidden")
    return f

class Interpreter:
    def __init__(self,tree,budget=MAX_STEPS):
        self.tree=tree; self.remaining=min(budget,MAX_STEPS); self.steps=0; self.trace=[]
    def tick(self):
        self.remaining-=1; self.steps+=1
        if self.remaining<0: raise BudgetError("Execution step limit")
    def sequence(self,v):
        if type(v) not in (list,tuple,str,dict,set): raise PolicyError("Not a bounded iterable")
        return v
    def binary(self,op,a,b):
        t=type(op)
        if t==ast.Mult:
            if isinstance(a,(list,tuple,str)) and type(b) is int:
                if len(a)*max(0,b)>(MAX_TEXT if type(a) is str else MAX_ITEMS): raise BudgetError("Repetition limit")
            if isinstance(b,(list,tuple,str)) and type(a) is int:
                if len(b)*max(0,a)>(MAX_TEXT if type(b) is str else MAX_ITEMS): raise BudgetError("Repetition limit")
        if t==ast.Pow and (type(b) is not int or abs(b)>6): raise BudgetError("Exponent limit")
        if t==ast.Mod and type(a) is str: raise PolicyError("String interpolation forbidden")
        return checked(OPS[t](a,b))
    def index(self,n,e):
        if isinstance(n,ast.Slice):
            return slice(*(self.expr(x,e) if x is not None else None for x in (n.lower,n.upper,n.step)))
        return self.expr(n,e)
    def assign(self,n,v,e):
        self.tick(); checked(v)
        if isinstance(n,ast.Name): e[n.id]=v
        elif isinstance(n,(ast.Tuple,ast.List)):
            values=list(self.sequence(v))
            if len(values)!=len(n.elts): raise PolicyError("Unpacking width differs")
            for target,item in zip(n.elts,values): self.assign(target,item,e)
        elif isinstance(n,ast.Subscript):
            obj=self.expr(n.value,e); idx=self.index(n.slice,e)
            if type(obj) not in (list,dict) or isinstance(idx,slice): raise PolicyError("Only list/dict item assignment")
            obj[idx]=v; checked(obj)
        else: raise PolicyError("Unsupported assignment target")
    def call_builtin(self,name,args,kwargs):
        if name=="range":
            result=range(*args)
            if len(result)>MAX_ITEMS: raise BudgetError("Range limit")
            return list(result)
        if name in ("enumerate","zip","reversed"):
            if name=="enumerate": value=list(enumerate(*args,**kwargs))
            elif name=="zip": value=list(zip(*args))
            else: value=list(reversed(*args))
            return checked(value)
        if name=="sorted":
            if set(kwargs)-{"reverse"}: raise PolicyError("Only reverse sorting is permitted")
            return checked(sorted(*args,**kwargs))
        fun={"len":len,"sum":sum,"min":min,"max":max,"abs":abs,"round":round,"list":list,"tuple":tuple,
             "set":set,"dict":dict,"str":str,"int":int,"float":float,"bool":bool,"all":all,"any":any}[name]
        if kwargs: raise PolicyError("Builtin keyword arguments forbidden")
        if name=="int" and args and type(args[0]) is str and len(args[0])>30: raise BudgetError("Numeric conversion limit")
        return checked(fun(*args))
    def call_method(self,obj,name,args,kwargs):
        typ=type(obj)
        if name not in METHODS.get(typ,()) or kwargs: raise PolicyError("Method unavailable for this value")
        if typ is str:
            if name=="join":
                if len(args)!=1 or type(args[0]) not in (list,tuple): raise PolicyError("Join expects a sequence")
                if any(type(v) is not str for v in args[0]) or sum(len(v) for v in args[0])+max(0,len(args[0])-1)*len(obj)>MAX_TEXT:
                    raise BudgetError("Join size limit")
            if name=="replace" and len(args)>=2 and all(type(x) is str for x in args[:2]):
                old,new=args[:2]; max_count=obj.count(old) if old else len(obj)+1
                if len(args)==3: max_count=min(max_count,max(0,args[2])) if args[2]>=0 else max_count
                if len(obj)+max_count*max(0,len(new)-len(old))>MAX_TEXT: raise BudgetError("Replace size limit")
        if typ is list and name=="extend" and (len(args)!=1 or len(obj)+len(self.sequence(args[0]))>MAX_ITEMS):
            raise BudgetError("Extend size limit")
        if typ is list and name=="append" and len(obj)>=MAX_ITEMS: raise BudgetError("Append size limit")
        result=getattr(obj,name)(*args)  # exact built-in type and method allowlist above
        if typ is dict and name in ("items","keys","values"): result=list(result)
        checked(obj)
        return checked(result)
    def comp(self,n,e):
        local=dict(e); acc=[]
        def visit(level):
            self.tick()
            if level==len(n.generators):
                if len(acc)>=MAX_ITEMS: raise BudgetError("Comprehension size limit")
                if isinstance(n,ast.DictComp): acc.append((self.expr(n.key,local),self.expr(n.value,local)))
                else: acc.append(self.expr(n.elt,local))
                return
            g=n.generators[level]
            for v in self.sequence(self.expr(g.iter,local)):
                self.assign(g.target,v,local)
                if all(self.expr(c,local) for c in g.ifs): visit(level+1)
        visit(0)
        return checked(dict(acc) if isinstance(n,ast.DictComp) else set(acc) if isinstance(n,ast.SetComp) else acc)
    def expr(self,n,e):
        self.tick()
        if isinstance(n,ast.Constant): return checked(n.value)
        if isinstance(n,ast.Name):
            if n.id not in e: raise PolicyError("Undefined name: "+n.id)
            return e[n.id]
        if isinstance(n,ast.List): return checked([self.expr(a,e) for a in n.elts])
        if isinstance(n,ast.Tuple): return checked(tuple(self.expr(a,e) for a in n.elts))
        if isinstance(n,ast.Set): return checked(set(self.expr(a,e) for a in n.elts))
        if isinstance(n,ast.Dict): return checked({self.expr(k,e):self.expr(v,e) for k,v in zip(n.keys,n.values)})
        if isinstance(n,ast.BinOp): return self.binary(n.op,self.expr(n.left,e),self.expr(n.right,e))
        if isinstance(n,ast.UnaryOp):
            v=self.expr(n.operand,e)
            return checked(not v if isinstance(n.op,ast.Not) else -v if isinstance(n.op,ast.USub) else +v)
        if isinstance(n,ast.BoolOp):
            result=None
            for child in n.values:
                result=self.expr(child,e)
                if isinstance(n.op,ast.And) and not result or isinstance(n.op,ast.Or) and result: return result
            return result
        if isinstance(n,ast.Compare):
            a=self.expr(n.left,e)
            for op,right in zip(n.ops,n.comparators):
                b=self.expr(right,e)
                outcome=bool(CMP[type(op)](a,b))
                self.trace.append({"line":n.lineno,"operator":type(op).__name__,"left":repr(a)[:90],"right":repr(b)[:90],"result":outcome})
                if len(self.trace)>12:self.trace.pop(0)
                if not outcome: return False
                a=b
            return True
        if isinstance(n,ast.IfExp): return self.expr(n.body if self.expr(n.test,e) else n.orelse,e)
        if isinstance(n,ast.Subscript):
            obj=self.expr(n.value,e)
            if type(obj) not in (list,tuple,str,dict): raise PolicyError("Value not subscriptable")
            return checked(obj[self.index(n.slice,e)])
        if isinstance(n,ast.Call):
            args=[self.expr(a,e) for a in n.args]; kw={k.arg:self.expr(k.value,e) for k in n.keywords}
            if isinstance(n.func,ast.Name): return self.call_builtin(n.func.id,args,kw)
            return self.call_method(self.expr(n.func.value,e),n.func.attr,args,kw)
        if isinstance(n,(ast.ListComp,ast.DictComp,ast.SetComp,ast.GeneratorExp)): return self.comp(n,e)
        raise PolicyError("Unsupported expression: "+type(n).__name__)
    def block(self,body,e):
        for n in body: self.stmt(n,e)
    def stmt(self,n,e):
        self.tick()
        if isinstance(n,ast.Return): raise _Return(self.expr(n.value,e) if n.value is not None else None)
        if isinstance(n,ast.Assign):
            v=self.expr(n.value,e)
            for target in n.targets: self.assign(target,v,e)
        elif isinstance(n,ast.AugAssign):
            value=self.binary(n.op,self.expr(n.target,e),self.expr(n.value,e)); self.assign(n.target,value,e)
        elif isinstance(n,ast.If): self.block(n.body if self.expr(n.test,e) else n.orelse,e)
        elif isinstance(n,(ast.For,ast.While)):
            broke=False
            def loop():
                if isinstance(n,ast.For):
                    for item in self.sequence(self.expr(n.iter,e)):
                        self.tick(); self.assign(n.target,item,e); yield None
                else:
                    while self.expr(n.test,e):
                        self.tick(); yield None
            for _ in loop():
                try: self.block(n.body,e)
                except _Continue: continue
                except _Break: broke=True; break
            if not broke: self.block(n.orelse,e)
        elif isinstance(n,ast.Expr): self.expr(n.value,e)
        elif isinstance(n,ast.Break): raise _Break()
        elif isinstance(n,ast.Continue): raise _Continue()
        elif isinstance(n,ast.Pass): return
        else: raise PolicyError("Unsupported statement: "+type(n).__name__)
    def run(self,args):
        names=[a.arg for a in self.tree.args.args]
        if type(args) is not list or len(args)!=len(names): raise PolicyError("Argument count differs")
        checked(args)
        env=dict(zip(names,copy.deepcopy(args)))
        try: self.block(self.tree.body,env)
        except _Return as ret: return checked(ret.value)
        except (_Break,_Continue): raise PolicyError("Loop control outside loop")
        return None

def evaluate(source,function_name,params,args):
    interpreter=Interpreter(validate(source,function_name,params))
    result=interpreter.run(args)
    return result,interpreter.steps


