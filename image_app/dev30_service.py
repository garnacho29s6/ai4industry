"""Separate QA entrypoint. The normal service and production overlay are untouched."""
import os,time,json,hashlib,threading
from pathlib import Path
from fastapi import HTTPException,Request
from pydantic import BaseModel,Field
import service as baseline

_instance=None
_original=baseline.Service

def verify_shadow():
    from release_v215 import OVERLAY
    d=OVERLAY/'dev30_shadow';m=json.loads((d/'manifest.json').read_text());files={str(p.relative_to(d)) for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'}
    if files!=set(m):raise ValueError('shadow file inventory mismatch')
    for n,h in m.items():
        if hashlib.sha256((d/n).read_bytes()).hexdigest()!=h:raise ValueError('shadow hash: '+n)
    return len(m)

class ShadowService(_original):
    def __init__(self,ai):
        global _instance
        super().__init__(ai);self._dev30=None;self._shadow_error=None;self._shadow_lock=threading.Lock()
        if os.getenv('AI4I_DEV30_SHADOW','off')=='on':
            try:
                n=verify_shadow()
                from dev30_shadow.integration import RuntimeShadow
                self._dev30=RuntimeShadow(self.fullbook_binding)
                print('DEV30_READY',json.dumps(dict(self._dev30.info,manifest_files=n)),flush=True)
            except Exception as e:
                self._shadow_error=type(e).__name__+': '+str(e)[:180];print('DEV30_DISABLED',self._shadow_error,flush=True)
        _instance=self
    def solve(self,raw):
        # Outer lock serializes baseline + read-only audit. Baseline retains its own lock.
        with self._shadow_lock:
            t=time.perf_counter();r=super().solve(raw);baseline_ms=(time.perf_counter()-t)*1000
            if self._dev30 is not None:
                try:
                    a=self._dev30.inspect(raw,r);a['baseline_ms']=baseline_ms
                    print('DEV30_SHADOW',json.dumps(a,ensure_ascii=False,default=str),flush=True)
                except Exception as e:print('DEV30_ERROR',type(e).__name__,flush=True)
            return r # same object, no added fields, no override or prompt mutation

# Only this opt-in entrypoint changes the class used by the app's lifespan loader.
baseline.Service=ShadowService
app=baseline.app
class AuditInput(BaseModel):
    raw:str=Field(min_length=1,max_length=3000)
    model_config={'extra':'forbid'}

def enabled(req):
    if os.getenv('AI4I_DEV30_QA','off')!='on' or req.client is None or req.client.host not in ('127.0.0.1','::1'):raise HTTPException(404,'Not enabled')
    if _instance is None:raise HTTPException(503,'Not initialized')
    return _instance

@app.get('/api/dev30/status')
def status(req:Request):
    s=enabled(req);return {'ready':s._dev30 is not None,'error':s._shadow_error,'info':s._dev30.info if s._dev30 else None}

@app.post('/api/dev30/audit')
def audit(x:AuditInput,req:Request):
    s=enabled(req)
    if s._dev30 is None:raise HTTPException(503,'Shadow unavailable')
    with s._shadow_lock:return s._dev30.inspect(x.raw)
