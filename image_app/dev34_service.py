"""Opt-in DEV3.4 trial entrypoint. Normal service remains baseline.
Default shadow; explicit trial env only, no remotely controlled promotion.
"""
import os,json,threading
from fastapi import HTTPException,Request
from pydantic import BaseModel,Field
import dev30_service as prior
import service as baseline
from dev30_shadow.gate34 import ReliabilityGate,response

_instance=None
class GuardService(prior._original):
    def __init__(self,ai):
        global _instance
        super().__init__(ai);self.guard_lock=threading.Lock();self.gate=None;self.error=None
        mode=os.getenv('AI4I_DEV34_MODE','shadow')
        try:
            if mode in ('shadow','trial'):
                prior.verify_shadow()
                from dev30_shadow.integration import RuntimeShadow
                from sample_parser import engine_probe
                def native(raw,v):
                    if self.identity()!=self.ids:raise RuntimeError('model identity')
                    q,policy=engine_probe(raw)
                    from ai4industry.scoring import parse
                    from ai4industry.competition import format_answer
                    expected=response(raw,v,0,policy)
                    label=expected["canonical_answer"]
                    if parse(label,q) is None or format_answer(label,q,"human")!=expected["answer"]:raise RuntimeError("native output contract mismatch")
                    return policy
                self.gate=ReliabilityGate(RuntimeShadow(self.fullbook_binding,True,True),mode,native)
        except Exception as e:self.error=type(e).__name__+': '+str(e)[:120]
        _instance=self
    def solve(self,raw):
        with self.guard_lock:
            if self.gate is None:return super().solve(raw)
            # Live kill switch; mode cannot be upgraded remotely.
            current=os.getenv('AI4I_DEV34_MODE','shadow')
            if current=='off':return super().solve(raw)
            if current!='trial' and self.gate.mode=='trial':self.gate.mode='shadow'
            r=self.gate.run(raw,super().solve)
            from dev30_shadow.integration import raw_id
            print('DEV34_GATE',json.dumps(dict(self.gate.last,raw_sha256=raw_id(raw)),ensure_ascii=False,default=str),flush=True)
            return r
baseline.Service=GuardService
app=baseline.app
class Text(BaseModel):
    raw:str=Field(min_length=1,max_length=3000)
    model_config={'extra':'forbid'}
def qa(req):
    if os.getenv('AI4I_DEV34_QA','off')!='on' or req.client is None or req.client.host not in ('127.0.0.1','::1'):raise HTTPException(404,'Not enabled')
    if _instance is None:raise HTTPException(503,'Not initialized')
    return _instance
@app.get('/api/dev34/status')
def status(req:Request):
    s=qa(req);return {'ready':s.gate is not None,'error':s.error,'mode':s.gate.mode if s.gate else 'off','circuit_open':s.gate.tripped if s.gate else None,'info':s.gate.shadow.info if s.gate else None}
@app.post('/api/dev34/baseline')
def original(x:Text,req:Request):
    s=qa(req)
    with s.guard_lock:return prior._original.solve(s,x.raw)
@app.post('/api/dev34/audit')
def audit(x:Text,req:Request):
    s=qa(req)
    if s.gate is None:raise HTTPException(503,'Not initialized')
    from dev30_shadow.gate34 import authorize
    with s.guard_lock:
        p=s.gate.shadow.inspect(x.raw);v,why=authorize(x.raw,p,s.gate.shadow.binding);return {'proof':p,'eligible':v,'reason':why}
