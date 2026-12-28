"""Verified Qwen3-4B GGUF adapter, local and separate from function mode."""
from __future__ import annotations
import hashlib,json,socket,subprocess,tempfile,time,urllib.request
from local_coder import LocalCoder,RUNTIME,SERVER,strict_object

MODEL=RUNTIME/"Qwen3-4B-Q4_K_M.gguf"
SHA="7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"
REVISION="bc640142c66e1fdd12af0bd68f40445458f3869b"
MODEL_ID="Qwen3-4B Q4_K_M (Apache-2.0)"
class Qwen3RepoCoder(LocalCoder):
    model_id=MODEL_ID
    model_sha256=SHA
    def __init__(self,gpu_layers=99):
        super().__init__(SERVER,MODEL)
        if not 0<=gpu_layers<=99:raise ValueError("Invalid GPU layer count")
        self.gpu_layers=gpu_layers
    def __enter__(self):
        if not self.server.is_file() or not self.model.is_file():raise RuntimeError("Verified Qwen3 4B checkpoint missing")
        with self.model.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=SHA:raise RuntimeError("Qwen3 checkpoint SHA-256 mismatch")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));self.port=sock.getsockname()[1]
        self.log=tempfile.TemporaryFile(mode="w+b")
        try:
            self.process=subprocess.Popen([str(self.server),"-m",str(self.model),"--host","127.0.0.1","--port",str(self.port),
                "--api-key",self.key,"--no-webui","--device","Vulkan0","-ngl",str(self.gpu_layers),"-c","4096","-np","1","-t","4",
                "--jinja","--chat-template-kwargs",'{"enable_thinking":false}',"--reasoning-budget","0"],cwd=self.server.parent,
                stdout=self.log,stderr=self.log,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            deadline=time.monotonic()+150
            while time.monotonic()<deadline:
                if self.process.poll() is not None:raise RuntimeError("Qwen3 4B server exited during startup")
                try:
                    with self.opener.open(urllib.request.Request(self.url("/health"),headers={"Authorization":"Bearer "+self.key}),timeout=2) as r:
                        if r.status==200:return self
                except OSError:time.sleep(.5)
            raise RuntimeError("Qwen3 4B startup timed out")
        except BaseException:
            self.__exit__(None,None,None);raise
    def ask(self,system,prompt,schema,attempt=0,max_tokens=600):
        if self.process is None or self.process.poll() is not None:raise RuntimeError("Qwen3 server not running")
        self.calls+=1
        payload={"messages":[{"role":"system","content":system},{"role":"user","content":prompt+"\n/no_think"}],
                 "temperature":0.15 if attempt<=1 else .35,"seed":41+attempt,"max_tokens":max_tokens,
                 "response_format":{"type":"json_object","schema":schema},"chat_template_kwargs":{"enable_thinking":False}}
        req=urllib.request.Request(self.url("/v1/chat/completions"),data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
            headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"})
        with self.opener.open(req,timeout=120) as r:raw=r.read(100001)
        if len(raw)>100000:raise ValueError("Qwen3 response too large")
        item=json.loads(raw)["choices"][0]
        if item.get("finish_reason")=="length":raise ValueError("Qwen3 response truncated")
        return strict_object(item["message"]["content"])
    def ask_code(self,prompt,attempt=0,max_tokens=450):
        # Python source is returned directly instead of double-escaping it in
        # a JSON string. The controller still performs AST/signature checks.
        if self.process is None or self.process.poll() is not None:raise RuntimeError("Qwen3 server not running")
        self.calls+=1
        payload={"messages":[{"role":"system","content":"You are a Python function repair engineer. Output exactly one corrected Python function, without explanations or imports. Keep its name and parameters. Bare Python or a single Python code fence only."},
                 {"role":"user","content":prompt+"\n/no_think"}],
                 "temperature":0.1 if attempt<=1 else .4,"seed":71+attempt,"max_tokens":max_tokens,
                 "chat_template_kwargs":{"enable_thinking":False}}
        req=urllib.request.Request(self.url("/v1/chat/completions"),data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
            headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"})
        with self.opener.open(req,timeout=120) as r:raw=r.read(100001)
        if len(raw)>100000:raise ValueError("Code response too large")
        item=json.loads(raw)["choices"][0]
        if item.get("finish_reason")=="length":raise ValueError("Code response truncated")
        code=item["message"].get("content")
        if not isinstance(code,str):raise ValueError("No code returned")
        return {"code":code}
    def json(self,system,payload,schema,max_tokens=500):
        return self.ask(system,json.dumps(payload,ensure_ascii=False),schema,attempt=int(payload.get("attempt",0)),max_tokens=max_tokens)
