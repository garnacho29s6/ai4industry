"""DEV4 integrated opt-in service; default visual shadow, original TEXT/CALC guard."""
import os,json,threading,hashlib
from pathlib import Path
from fastapi import HTTPException,Request
from pydantic import BaseModel,Field
import dev34_service as prior
import service as baseline
from dev40_visual.planner import VisualPlanner,verified_asset_binding
from dev40_visual.gate import VisualGate
from dev30_shadow.integration import raw_id
from dev40_visual.gc_diag import GCTrace
_instance=None

def verify_visual():
    import dev40_visual
    d=Path(dev40_visual.__file__).parent;m=json.loads((d/'manifest.json').read_text());actual={str(x.relative_to(d)) for x in d.rglob('*') if x.is_file() and '__pycache__' not in x.parts and x.name!='manifest.json'}
    if actual!=set(m):raise ValueError('visual inventory')
    for n,h in m.items():
        if hashlib.sha256((d/n).read_bytes()).hexdigest()!=h:raise ValueError('visual hash '+n)
    return len(m)

class VisualService(prior.GuardService):
    def __init__(self,ai):
        global _instance
        super().__init__(ai);self.visual_lock=threading.Lock();self.visual=None;self.visual_error=None;self.qa_gc=None
        mode=os.getenv('AI4I_DEV40_MODE','shadow')
        try:
            if mode in ('shadow','trial'):
                verify_visual()
                from ai4industry.runtime import ROOT
                bound,variants=verified_asset_binding(ROOT,self.fullbook_binding);p=VisualPlanner(bound);p.info['verified_variant_files']=len(variants);p.info['unbound_reviewed_figures']=sorted({r['asset_id'] for r in p.rows.values()}-p.bound)
                if not p.info['bound_figures']:raise ValueError('no bound figures')
                def native(raw,v):
                    if self.identity()!=self.ids:raise RuntimeError('model identity')
                    from sample_parser import engine_probe,split_sample
                    from ai4industry.scoring import parse
                    from ai4industry.competition import format_answer
                    q,policy=engine_probe(raw);(_,kind),_,_=split_sample(raw)
                    label=('True' if v=='A' else 'False') if kind=='true_false' else ','.join(v)
                    expected=('Đ' if v=='A' else 'S') if kind=='true_false' else ','.join(v)
                    if parse(label,q) is None or format_answer(label,q,'human')!=expected:raise RuntimeError('native visual output mismatch')
                    return policy
                self.visual=VisualGate(p,mode,native)
        except Exception as e:self.visual_error=type(e).__name__+': '+str(e)[:180]
        _instance=self
    def solve(self,raw):
        with self.visual_lock:
            if self.visual is None or os.getenv('AI4I_DEV40_MODE','shadow')=='off':return super().solve(raw)
            if os.getenv('AI4I_DEV40_MODE','shadow')!='trial' and self.visual.mode=='trial':self.visual.mode='shadow'
            r=self.visual.run(raw,super().solve)
            print('DEV40_GATE',json.dumps(dict(self.visual.last,raw_sha256=raw_id(raw)),ensure_ascii=False),flush=True)
            return r
baseline.Service=VisualService
app=baseline.app
class Text(BaseModel):
    raw:str=Field(min_length=1,max_length=3000)
    model_config={'extra':'forbid'}
def qa(req):
    if os.getenv('AI4I_DEV40_QA','off')!='on' or req.client is None or req.client.host not in ('127.0.0.1','::1'):raise HTTPException(404,'Not enabled')
    if _instance is None:raise HTTPException(503,'Not initialized')
    return _instance
@app.get('/api/dev40/status')
def status(req:Request):
    s=qa(req);return {'ready':s.visual is not None,'error':s.visual_error,'mode':s.visual.mode if s.visual else 'off','circuit_open':s.visual.tripped if s.visual else None,'info':s.visual.planner.info if s.visual else None}
@app.post('/api/dev40/audit')
def audit(x:Text,req:Request):
    s=qa(req)
    if s.visual is None:raise HTTPException(503,'Not initialized')
    with s.visual_lock:return s.visual.planner.inspect(x.raw)
@app.get('/api/dev40/memory')
def memory(req:Request):
    s=qa(req)
    with s.visual_lock:
        import torch
        if not torch.cuda.is_available():return {'cuda':False}
        return {'cuda':True,'allocated_bytes':torch.cuda.memory_allocated(),'reserved_bytes':torch.cuda.memory_reserved(),'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),'scope':'PyTorch process since startup, excludes external allocations'}

# Explicit loopback-only QA controls; unavailable in default shadow/production.
def gc_qa(req):
    s=qa(req)
    if os.getenv('AI4I_DEV40_GC_QA','off')!='on' or os.getenv('AI4I_DEV40_MODE','shadow')!='trial' or os.getenv('AI4I_DEV34_MODE','shadow')!='trial':
        raise HTTPException(404,'GC QA not enabled')
    return s

@app.post('/api/dev40/gc-preflight')
def gc_preflight(req:Request):
    s=gc_qa(req)
    with s.visual_lock, s.guard_lock:
        if s.qa_gc is not None:raise HTTPException(409,'GC preflight already done')
        s.qa_gc=GCTrace()
        return s.qa_gc.prepare(freeze=os.getenv('AI4I_DEV40_GC_FREEZE','off')=='on')

@app.get('/api/dev40/gc-status')
def gc_status(req:Request):
    s=gc_qa(req)
    if s.qa_gc is None:raise HTTPException(503,'GC QA not prepared')
    return s.qa_gc.status()

@app.post('/api/dev40/text-audit')
def text_audit(x:Text,req:Request):
    s=gc_qa(req)
    if s.qa_gc is None:raise HTTPException(503,'GC QA not prepared')
    seq=s.qa_gc.total
    # Identical old audit path, with collection telemetry outside the proof.
    result=prior.audit(x,req)
    result['gc_trace']=s.qa_gc.since(seq)
    return result
