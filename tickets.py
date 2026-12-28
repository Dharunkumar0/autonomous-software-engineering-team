"""Original educational repair tickets and trusted independent graders.

Agent prompts receive only public cases. Held-out cases are compared after the
candidate is frozen; they are deliberately not given to any LLM role.
"""
from __future__ import annotations
import json
import math
from collections import Counter
from dataclasses import dataclass
from safe_runner import checked, PolicyError

@dataclass(frozen=True)
class Case:
    args:list
    expected:object
    def as_dict(self): return {"args":self.args,"expected":self.expected}

@dataclass(frozen=True)
class Ticket:
    id:str
    title:str
    group:str
    function:str
    params:tuple
    spec:str
    original:str
    public:tuple
    heldout:tuple
    oracle:object=None
    def prompt(self):
        return {"id":self.id,"title":self.title,"function":self.function,"parameters":list(self.params),
                "requirement":self.spec,"existing_code":self.original,
                "public_tests":[x.as_dict() for x in self.public]}

def require(ok,message="Invalid test input"):
    if not ok: raise ValueError(message)

def ints(v):
    require(type(v) is list and len(v)<=80 and all(type(x) is int and abs(x)<=1000 for x in v))
    return v

def strings(v):
    require(type(v) is list and len(v)<=80 and all(type(x) is str and len(x)<=100 for x in v))
    return v

def text(v):
    require(type(v) is str and len(v)<=300)
    return v

def stable_unique(items):
    require(type(items) is list and len(items)<=80 and all(type(x) in (str,int) for x in items))
    return list(dict.fromkeys(items))
def normalize_tags(tags):
    return list(dict.fromkeys(t.strip().lower() for t in strings(tags) if t.strip()))
def count_words(s):
    return dict(Counter(text(s).lower().split()))
def chunk(items,size):
    ints(items); require(type(size) is int and -80<=size<=80)
    return [items[i:i+size] for i in range(0,len(items),size)] if size>0 else []
def balanced(s):
    stack=[]; pair={")":"(","]":"[","}":"{"}
    for c in text(s):
        if c in "([{": stack.append(c)
        elif c in pair:
            if not stack or stack.pop()!=pair[c]: return False
    return not stack
def merge_stock(initial,updates):
    require(type(initial) is dict and all(type(k) is str and type(v) is int and abs(v)<=1000 for k,v in initial.items()) and len(initial)<=80)
    require(type(updates) is list and len(updates)<=80 and all(type(row) is list and len(row)==2 and type(row[0]) is str and type(row[1]) is int and abs(row[1])<=1000 for row in updates))
    result=initial.copy()
    for name,delta in updates: result[name]=result.get(name,0)+delta
    return result
def longest(s):
    last=None; current=best=0
    for c in text(s):
        current=current+1 if c==last else 1
        last=c; best=max(best,current)
    return best
def rle(s):
    result=[]
    for c in text(s):
        if result and result[-1][0]==c: result[-1][1]+=1
        else: result.append([c,1])
    return result
def coverage(intervals):
    require(type(intervals) is list and len(intervals)<=80 and all(type(row) is list and len(row)==2 and all(type(k) is int and abs(k)<=1000 for k in row) and row[0]<=row[1] for row in intervals))
    total=0; end=None
    for a,b in sorted(intervals):
        if end is None or a>end: total+=b-a; end=b
        elif b>end: total+=b-end; end=b
    return total
def moving_average(nums,window):
    ints(nums); require(type(window) is int and -80<=window<=80)
    return [sum(nums[i:i+window])/window for i in range(len(nums)-window+1)] if 0<window<=len(nums) else []

def make(id,title,group,function,params,spec,original,oracle,public_inputs,heldout_inputs):
    def cases(inputs):
        result=[]
        for args in inputs:
            checked(args)
            result.append(Case(args,checked(oracle(*args))))
        return tuple(result)
    p,h=cases(public_inputs),cases(heldout_inputs)
    fingerprints=lambda group:{json.dumps(c.args,sort_keys=True) for c in group}
    if not p or len(h)<3 or fingerprints(p)&fingerprints(h): raise ValueError("Invalid benchmark split")
    return Ticket(id,title,group,function,params,spec,original,p,h,oracle)

TICKETS=[
    make("unique","Stable de-duplication","development","stable_unique",("items",),
         "Return a list with duplicates removed, keeping first occurrence order. Input is a list of integers or strings. Empty list returns empty list.",
         "def stable_unique(items):\n    return sorted(items)\n",stable_unique,
         [[[3,1,3,2]], [["b","a","b"]], [[]]],
         [[[2,2,2]], [[5,4,3,4,5]], [["z","x","y","x"]], [[0,-1,0,1]]]),
    make("tags","Normalize product tags","development","normalize_tags",("tags",),
         "Strip whitespace and lowercase each string. Remove empty normalized tags and duplicates. Keep first occurrence order. Return a list.",
         "def normalize_tags(tags):\n    return [tag.lower() for tag in tags if tag]\n",normalize_tags,
         [[[" Blue ","blue","RED"," "]],[["A","a"," B\t"]],[[]]],
         [[["\t", "  Green", "green ", "GREEN","Black"]],[["X"," X ","x"]],[["\n  "]],[["c","b","a","  B"]]]),
    make("words","Word frequency dictionary","development","count_words",("text",),
         "Split a string on whitespace, lowercase each word, and return a dictionary mapping each word to its count. Do not remove punctuation. Empty or whitespace-only text returns an empty dictionary.",
         "def count_words(text):\n    counts = {}\n    for word in text.split():\n        counts[word] = 1\n    return counts\n",count_words,
         [["Hi hi bye"],["a   a\tb"],[""]],
         [["Go GO go!"],["\t\n "],["Tea coffee TEA tea"],["x y x y z"]]),
    make("chunks","Chunk a list without dropping the tail","challenge","chunk",("items","size"),
         "Split the integer list into consecutive sublists of at most size elements. Preserve order and include final partial chunk. For size <= 0 return []. Empty input returns [].",
         "def chunk(items,size):\n    return [items[i:i+size] for i in range(0,len(items)-size,size)]\n",chunk,
         [[[1,2,3,4,5],2],[[1,2,3,4],2],[[],3]],
         [[[7],5],[[1,2,3],0],[[2,5,8],1],[[1,2],-2],[[0,1,2,3,4,5],3]]),
    make("brackets","Balanced delimiter checker","challenge","balanced_brackets",("text",),
         "Return True exactly when (), [] and {} brackets are properly nested and matched. Ignore other characters. Empty input is balanced.",
         "def balanced_brackets(text):\n    return text.count('(')==text.count(')') and text.count('[')==text.count(']') and text.count('{')==text.count('}')\n",balanced,
         [["([]{})"],["([)]"],[""]],
         [[")("],["{[a+(b)]}"],["{{}"],["abc"],["[)"],["()[]{}"]]),
    make("stock","Apply stock adjustments","challenge","merge_stock",("initial","updates"),
         "Return a new dictionary of inventory counts. For each [name,delta] in updates add delta to existing count, defaulting to zero for missing names. Preserve names with zero or negative totals; do not overwrite with delta.",
         "def merge_stock(initial,updates):\n    result = dict(initial)\n    for name,delta in updates:\n        result[name]=delta\n    return result\n",merge_stock,
         [[{"pen":5},[["pen",-2],["book",4]]],[{},[["a",2],["a",3]]],[{"x":1},[]]],
         [[{"a":2},[["a",-2]]],[{"p":4,"q":1},[["q",-3],["p",2],["q",1]]],[{},[]],[{},[["new",-1]]]]),
    make("longest","Longest repeating character run","challenge","longest_run",("text",),
         "Return the maximum number of consecutive identical characters in the string. Empty string returns 0. Case sensitive.",
         "def longest_run(text):\n    return len(set(text))\n",longest,
         [["aaabbc"],["abc"],[""]],
         [["zzzz"],["abbbbbbaa"],["AaAA"],["xyxyxy"],["x"]]),
    make("rle","Run-length encoding","challenge","run_length_encode",("text",),
         "Return a list of [character, count] pairs for consecutive identical character runs in order. Do not combine separated runs of the same character. Empty input returns [].",
         "def run_length_encode(text):\n    return [[c,text.count(c)] for c in sorted(set(text))]\n",rle,
         [["aaabbba"],["abc"],[""]],
         [["z"],["xxxyxx"],["aAaA"],["1112221"],["  a  "]]),
    make("intervals","Measure union of intervals","challenge","covered_length",("intervals",),
         "Return total length covered by a list of integer half-open intervals [start,end], start<=end. Count overlap once. Input may be unsorted. Touching or zero-length intervals are allowed. Empty returns 0.",
         "def covered_length(intervals):\n    return sum(end-start for start,end in intervals)\n",coverage,
         [[[[1,4],[2,6]]],[[[5,7],[0,2]]],[[]]],
         [[[[3,3]]],[[[0,10],[2,4],[5,15]]],[[[-5,0],[0,5]]],[[[4,6],[1,3],[2,5]]],[[[1,2],[1,2]]]]),
    make("moving-average","Moving average window","challenge","moving_average",("nums","window"),
         "Return the mean of each consecutive full window of length window over an integer list. Use full windows only. If window<=0 or window>len(nums), return [].",
         "def moving_average(nums,window):\n    return [sum(nums[i:i+window])/window for i in range(len(nums)-window)]\n",moving_average,
         [[[1,2,3,4],2],[[4,8],2],[[1,2],3]],
         [[[1,3,5],1],[[3,-1,4,2],3],[[],1],[[1,2],0],[[0,1,2,3],2]]),
]
CATALOG={t.id:t for t in TICKETS}

def verify_generated(ticket,args,expected):
    """Use a trusted task oracle to prevent LLM-generated wrong expected labels."""
    if ticket.oracle is None: return False
    try:
        checked(args); checked(expected)
        if type(args) is not list or len(args)!=len(ticket.params): return False
        actual=checked(ticket.oracle(*args))
        def same(a,b):
            if type(a) is bool or type(b) is bool:return type(a) is type(b) and a==b
            if type(a) in (int,float) and type(b) in (int,float):return math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-8)
            if type(a)!=type(b):return False
            if isinstance(a,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
            if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
            return a==b
        return same(actual,expected)
    except (ValueError,TypeError,OverflowError,PolicyError,IndexError,KeyError):
        return False



def custom_ticket(title,function,params,spec,source,public_json,heldout_json):
    """Construct a user-scoped function ticket with explicit test cases; no oracle assumed."""
    from safe_runner import NAME,MAX_SOURCE
    import hashlib
    if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(spec,str) or not 1<=len(spec.strip())<=700:
        raise ValueError("Title and requirement must be short nonempty text")
    if type(function) is not str or not NAME.fullmatch(function) or "__" in function:
        raise ValueError("Invalid function name")
    if type(params) not in (list,tuple) or not 1<=len(params)<=4 or len(set(params))!=len(params) or any(type(p) is not str or not NAME.fullmatch(p) or "__" in p for p in params):
        raise ValueError("Supply 1-4 unique simple parameter names")
    if type(source) is not str or not 1<=len(source)<=MAX_SOURCE:raise ValueError("Existing function source must be 1-8000 characters")
    def read_cases(raw,minimum):
        if type(raw) is not str or len(raw)>20000:raise ValueError("Test JSON exceeds limit")
        values=json.loads(raw)
        if type(values) is not list or not minimum<=len(values)<=12:raise ValueError("Test list must contain required minimum and at most 12 cases")
        out=[];keys=set()
        for row in values:
            if type(row) is not dict or set(row)!={"args","expected"} or type(row["args"]) is not list or len(row["args"])!=len(params):
                raise ValueError("Each test must contain args array matching signature and expected value")
            checked(row["args"]);checked(row["expected"])
            key=json.dumps(row["args"],sort_keys=True)
            if key in keys:raise ValueError("Duplicate test inputs")
            keys.add(key);out.append(Case(row["args"],row["expected"]))
        return tuple(out),keys
    public,a=read_cases(public_json,2);held,b=read_cases(heldout_json,3)
    if a&b:raise ValueError("Public and held-out inputs must not overlap")
    rid=hashlib.sha256(json.dumps([title,function,list(params),spec,source],ensure_ascii=True).encode()).hexdigest()[:12]
    return Ticket("custom-"+rid,title.strip(),"user-defined",function,tuple(params),spec.strip(),source,public,held,None)

def rotate(items,k):
    ints(items);require(type(k) is int and abs(k)<=1000)
    if not items:return []
    k=k%len(items)
    return items[-k:]+items[:-k] if k else items[:]
def parse_pairs(s):
    result={}
    for part in text(s).split("&"):
        if "=" not in part:continue
        key,value=part.split("=",1)
        if key:result[key]=value
    return result
def compress(seq):
    ints(seq);require(seq==sorted(set(seq)))
    if not seq:return []
    runs=[];start=last=seq[0]
    for x in seq[1:]:
        if x==last+1:last=x
        else:
            runs.append(str(start) if start==last else str(start)+"-"+str(last));start=last=x
    runs.append(str(start) if start==last else str(start)+"-"+str(last))
    return runs

MORE=[
    make("rotate","Rotate list by signed offset","validation","rotate_right",("items","k"),
         "Return a list rotated right by k positions. Negative k rotates left. Any integer k is allowed, wrap by list length. Empty list returns [].",
         "def rotate_right(items,k):\n    return items[-k:]+items[:-k]\n",rotate,
         [[[1,2,3],1],[[1,2,3],5],[[],4]],
         [[[10,20,30,40],-1],[[9],99],[[2,4,6,8],0],[[1,2,3],-5]]),
    make("pairs","Parse simple query key-value pairs","validation","parse_pairs",("text",),
         "Split text on '&'. Each part with '=' is split at the FIRST '='. Ignore parts lacking '=' and empty keys. Allow empty values, keep exact casing, and last occurrence of a key wins. Do not URL-decode. Return a dictionary.",
         "def parse_pairs(text):\n    result={}\n    for part in text.split('&'):\n        key,value=part.split('=')\n        result[key]=value\n    return result\n",parse_pairs,
         [["a=1&b=2"],["a=1&bad&a=3"],["x=a=b&=ignored"]],
         [[""],["k=&K=2"],["a=1&&b=2&flag"],["=x&x=&x=3"],["v=a=b=c"]]),
    make("ranges","Compress consecutive integers into ranges","validation","compress_ranges",("nums",),
         "Input is a sorted list of distinct integers. Return a list of strings describing maximal consecutive runs in order. Single value as str(value), longer runs as str(start)+'-'+str(end). Empty list returns []. Negative numbers are allowed.",
         "def compress_ranges(nums):\n    return [str(x) for x in nums]\n",compress,
         [[[1,2,3,5,7,8]],[[]],[[4]]],
         [[[-3,-2,-1,1,2]],[[0,1]],[[1,3,5]],[[10,11,12,13]],[[0]]])
]
CATALOG.update({ticket.id:ticket for ticket in MORE})


