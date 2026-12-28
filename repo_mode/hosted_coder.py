"""Optional Hugging Face hosted adapter; OFF by default.
Never invoke without separately authorized billing and source disclosure.
"""
from __future__ import annotations
import os,json,urllib.request,urllib.error
from local_coder import strict_object
MODEL="Qwen/Qwen3-Coder-480B-A35B-Instruct:deepinfra"
URL="https://router.huggingface.co/v1/chat/completions"
class HostedCoder:
    def __init__(self,*,allow_paid=False,allow_source_disclosure=False):
        if not (allow_paid and allow_source_disclosure):raise RuntimeError("Hosted mode disabled: requires separate cost and code-sharing approval.")
        self.token=os.environ.get("HF_TOKEN","").strip()
        if not self.token:raise RuntimeError("Set HF_TOKEN privately in your environment; do not paste it into chat or source.")
        self.calls=0
    def __enter__(self):return self
    def __exit__(self,*args):self.token=""
    def ask(self,system,prompt,schema,attempt=0,max_tokens=600):
        self.calls+=1
        payload={"model":MODEL,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],"temperature":0.1,"max_tokens":max_tokens,
                 "response_format":{"type":"json_schema","json_schema":{"name":"agent_result","strict":True,"schema":schema}}}
        req=urllib.request.Request(URL,data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
        # No retry or alternative provider fallback; error must be visible.
        try:
            with urllib.request.urlopen(req,timeout=60) as r:raw=r.read(100001)
        except urllib.error.HTTPError as e:raise RuntimeError(f"Hosted inference returned HTTP {e.code}; stopped.") from None
        if len(raw)>100000:raise ValueError("Hosted output exceeds size limit")
        item=json.loads(raw)["choices"][0]
        if item.get("finish_reason")=="length":raise ValueError("Hosted response truncated")
        return strict_object(item["message"]["content"])
