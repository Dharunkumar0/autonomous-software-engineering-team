"""Pinned local coding-model adapter. No cloud API or external network at inference."""
from __future__ import annotations
import hashlib,json,os,secrets,socket,subprocess,tempfile,time,urllib.request
from pathlib import Path

RUNTIME=Path(os.environ.get("AI_ENGINEERING_RUNTIME",r"D:\AI-Scientist-Runtime")).expanduser()
SERVER=RUNTIME/"llama"/"llama-server.exe"
MODEL=RUNTIME/"qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"
SHA="cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046"
REVISION="f86cb2c1fa58255f8052cc32aeede1b7482d4361"
MODEL_ID="Qwen2.5-Coder-1.5B-Instruct Q4_K_M"

def strict_object(text):
    def pairs(values):
        result={}
        for k,v in values:
            if k in result: raise ValueError("Duplicate JSON key")
            result[k]=v
        return result
    value=json.loads(text,object_pairs_hook=pairs)
    if not isinstance(value,dict): raise ValueError("Expected JSON object")
    return value

class LocalCoder:
    """Short-lived, authenticated loopback llama.cpp; sequential role contexts."""
    def __init__(self,server=SERVER,model=MODEL):
        self.server=Path(server);self.model=Path(model);self.process=None;self.log=None
        self.key=secrets.token_hex(24);self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.calls=0
    def __enter__(self):
        if not self.server.is_file() or not self.model.is_file(): raise RuntimeError("Verified local coding model/runtime missing")
        with self.model.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=SHA: raise RuntimeError("Coding checkpoint SHA-256 mismatch")
        with socket.socket() as s:
            s.bind(("127.0.0.1",0));self.port=s.getsockname()[1]
        self.log=tempfile.TemporaryFile(mode="w+b")
        try:
            self.process=subprocess.Popen([str(self.server),"-m",str(self.model),"--host","127.0.0.1","--port",str(self.port),
                "--api-key",self.key,"--no-webui","--device","Vulkan0","-ngl","99","-c","4096","-np","1","-t","4"],
                cwd=self.server.parent,stdout=self.log,stderr=self.log,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            deadline=time.monotonic()+75
            while time.monotonic()<deadline:
                if self.process.poll() is not None: raise RuntimeError("Local coding server exited")
                try:
                    with self.opener.open(urllib.request.Request(self.url("/health"),headers={"Authorization":"Bearer "+self.key}),timeout=2) as r:
                        if r.status==200:return self
                except OSError: time.sleep(.5)
            raise RuntimeError("Local coding model did not become ready")
        except BaseException:
            self.__exit__(None,None,None);raise
    def __exit__(self,*args):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill();self.process.wait(timeout=5)
        if self.log is not None:self.log.close()
    def url(self,path): return f"http://127.0.0.1:{self.port}{path}"
    def json(self,system,payload,schema,max_tokens=500):
        if self.process is None or self.process.poll() is not None:raise RuntimeError("Coding model is not running")
        self.calls+=1
        data=json.dumps({"messages":[{"role":"system","content":system},{"role":"user","content":json.dumps(payload,ensure_ascii=True)}],
                         "temperature":(0.1 if not payload.get("attempt") or payload["attempt"]==1 else 0.45 if payload["attempt"]==2 else 0.65),
                         "seed":42+int(payload.get("attempt",0)),"max_tokens":max_tokens,
                         "response_format":{"type":"json_object","schema":schema}}).encode()
        req=urllib.request.Request(self.url("/v1/chat/completions"),data=data,
            headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"})
        with self.opener.open(req,timeout=75) as r:
            raw=r.read(100001)
        if len(raw)>100000:raise ValueError("Local model response too large")
        value=json.loads(raw)["choices"][0]
        if value.get("finish_reason")=="length":raise ValueError("Local response truncated")
        return strict_object(value["message"]["content"])


