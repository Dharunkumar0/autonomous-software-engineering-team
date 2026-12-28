"""Repository inference adapter using the already-installed Qwen Coder.
No additional checkpoint download. No hosted inference unless separately authorized.
"""
from __future__ import annotations
import json,urllib.request
from local_coder import LocalCoder,MODEL_ID,SHA,REVISION,strict_object
class RepoCoder(LocalCoder):
    def ask(self,system,prompt,schema,attempt=0,max_tokens=600):
        if self.process is None or self.process.poll() is not None:raise RuntimeError("Local model not running")
        self.calls+=1
        # Plain user prompt avoids the nested JSON-escaped prompt used in earlier trials.
        payload={"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],
                 "temperature":0.1 if attempt<=1 else .35,"seed":41+attempt,"max_tokens":max_tokens,
                 "response_format":{"type":"json_object","schema":schema}}
        req=urllib.request.Request(self.url("/v1/chat/completions"),data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
            headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"})
        with self.opener.open(req,timeout=90) as r:raw=r.read(100001)
        if len(raw)>100000:raise ValueError("Response too large")
        item=json.loads(raw)["choices"][0]
        if item.get("finish_reason")=="length":raise ValueError("Local response truncated")
        return strict_object(item["message"]["content"])
