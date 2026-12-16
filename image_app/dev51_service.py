"""Final RC. Same native API and fallback, format-only planner compatibility.
Trial requires explicit env. No QA endpoints outside loopback + opt-in.
"""
import os,json,time,threading
from fastapi import Request
from pydantic import BaseModel,Field
import dev40_service as prior
import dev34_service as text_service
import service as baseline
from compat51 import make_view,original_output_ok
from dev30_shadow.integration import raw_id

class FinalService(prior.VisualService):
    def __init__(self,ai):
        super().__init__(ai)
        self.request_lock=threading.Lock()
        self.compat_mode=os.getenv('AI4I_DEV51_COMPAT','shadow')
        if self.compat_mode not in ('off','shadow','trial'):self.compat_mode='off'
        self.calc52=None;self.calc52_error=None
        try:
            from gate52 import CalcGate
            from sample_parser import engine_probe
            from dev30_shadow.gate34 import response
            def native(raw,v):
                if self.identity()!=self.ids:raise RuntimeError('model identity')
                q,policy=engine_probe(raw)
                from ai4industry.scoring import parse
                from ai4industry.competition import format_answer
                expected=response(raw,v,0,policy);label=expected['canonical_answer']
                if parse(label,q) is None or format_answer(label,q,'human')!=expected['answer']:raise RuntimeError('native output mismatch')
                return policy
            self.calc52=CalcGate(self.fullbook_binding or {},os.getenv('AI4I_DEV52_MODE','shadow'),native)
        except Exception as e:self.calc52_error=type(e).__name__+': '+str(e)[:160]
    def _route(self,raw):
        start=time.perf_counter();detail={'raw_sha256':raw_id(raw),'view_sha256':None,'compat':'off','served':False,'visual':None,'text':None,'calc52':None}
        with self.visual_lock,self.guard_lock:
            try:
                # A running service may be downgraded but never upgraded via env.
                mode=os.getenv('AI4I_DEV51_COMPAT','shadow')
                if mode=='off':self.compat_mode='off'
                elif mode!='trial' and self.compat_mode=='trial':self.compat_mode='shadow'
                if self.compat_mode=='off':
                    from sample_parser import split_sample
                    try:view=raw if split_sample(raw) else None
                    except ValueError:view=None
                    q=None;why='explicit' if view else 'compat_off'
                else:view,q,why=make_view(raw)
                detail['compat']=why
                if view is None:return None,detail
                detail['view_sha256']=raw_id(view)
                vg,tg=self.visual,self.gate
                # Shadow compat never serves normalized input. Explicit inputs keep prior behavior.
                normalized=q is not None
                try:
                    for gate,env in ((vg,'AI4I_DEV40_MODE'),(tg,'AI4I_DEV34_MODE')):
                        if gate is None:continue
                        m=os.getenv(env,'shadow')
                        if m=='off':gate.mode='off'
                        elif m!='trial' and gate.mode=='trial':gate.mode='shadow'
                    # Temporarily restrict normalized views; leave original gate mode untouched afterward.
                    actual_v=vg.mode if vg else None;actual_t=tg.mode if tg else None
                    if normalized and self.compat_mode!='trial':
                        for gate in (vg,tg):
                            if gate and gate.mode=='trial':gate.mode='shadow'
                    def txt(_):
                        if tg is None:return None
                        r=tg.run(view,lambda _:None);detail['text']=tg.last;return r
                    r=vg.run(view,txt) if vg else txt(view)
                    if vg:detail['visual']=vg.last
                    cg=getattr(self,'calc52',None)
                    if cg is not None:
                        m=os.getenv('AI4I_DEV52_MODE','shadow')
                        if m=='off':cg.mode='off'
                        elif m!='trial' and cg.mode=='trial':cg.mode='shadow'
                        # Never bypass an earlier candidate in shadow or trial, even if it was not served.
                        if r is None and not any(x and x.get('eligible') for x in (detail['visual'],detail['text'])):
                            remaining=min(100,300-(time.perf_counter()-start)*1000-100)
                            r=cg.run(view,budget_ms=remaining,allow_trial=not normalized or self.compat_mode=='trial')
                            detail['calc52']=cg.last
                    if r is not None:
                        budget=200 if r['route']=='DEV40_VISUAL' else 300
                        if (time.perf_counter()-start)*1000>=budget:detail['reject']='combined_budget';return None,detail
                        if not original_output_ok(r,q):detail['reject']='original_output_contract';return None,detail
                        r['seconds']=time.perf_counter()-start
                        detail['served']=True
                    return r,detail
                finally:
                    if vg and 'actual_v' in locals():vg.mode=actual_v
                    if tg and 'actual_t' in locals():tg.mode=actual_t
            except Exception as e:
                detail['reject']='compat_exception:'+type(e).__name__;return None,detail
            finally:detail['overhead_ms']=(time.perf_counter()-start)*1000
    def solve(self,raw):
        # Fallback receives exact original raw once, not planner view.
        with self.request_lock:
            r,d=self._route(raw)
            print('DEV51_GATE',json.dumps(d,ensure_ascii=False,default=str),flush=True)
            return r if r is not None else text_service.prior._original.solve(self,raw)

baseline.Service=FinalService
app=baseline.app
class ProbeText(BaseModel):
    raw:str=Field(min_length=1,max_length=65536)
    model_config={'extra':'forbid'}

@app.post('/api/dev51/probe')
def probe(x:ProbeText,req:Request):
    s=prior.qa(req)
    if not isinstance(s,FinalService) or os.getenv('AI4I_DEV51_QA','off')!='on':
        from fastapi import HTTPException
        raise HTTPException(404,'Not enabled')
    with s.request_lock:r,d=s._route(x.raw)
    return {'response':r,'trace':d}

@app.get('/api/dev52/status')
def calc_status(req:Request):
    s=prior.qa(req)
    if not isinstance(s,FinalService) or os.getenv('AI4I_DEV51_QA','off')!='on':
        from fastapi import HTTPException
        raise HTTPException(404,'Not enabled')
    cg=s.calc52
    return {'ready':cg is not None,'error':s.calc52_error,'mode':cg.mode if cg else 'off','circuit_open':cg.tripped if cg else None,'counts':cg.counts if cg else {}}
