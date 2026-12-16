"""Separate, opt-in calculation gate. Source proof + native parser required.
No new model call. Existing TEXT/VISION precede this branch; original fallback untouched.
"""
import os,time,math
from planner52 import probe,warmup
from dev30_shadow.gate34 import response,layout
from dev30_shadow.integration import raw_id,canonical
from fullbook.compiler.constraints import State
from fullbook.compiler.matching import verify_options

class CalcGate:
    def __init__(self,binding,mode='shadow',native_check=None):
        self.binding=binding;self.mode=mode if mode in ('off','shadow','trial') else 'off';self.native_check=native_check;self.tripped=False;self.last=None;self.counts={}
        if self.mode!='off':
            warmup()
            # Pay cold SymPy/registry conversion cost before serving. No benchmark questions/gold.
            r='Câu 1. (Chọn 1 đáp án)\nTốc độ bit 250 kbit/s. Tính chu kỳ bit?\nA. 1 μs\nB. 2 μs\nC. 4 μs\nD. 8 μs'
            for _ in range(3):probe(r,binding)
    def run(self,view,*,budget_ms=100,allow_trial=True):
        t=time.perf_counter();p=None;reason='off';v=None;r=None
        try:
            if self.tripped:reason='circuit_open'
            elif self.mode!='off':
                if budget_ms<=0:reason='budget'
                elif layout(view) is None:reason='layout_or_visual'
                else:
                    p=probe(view,self.binding,budget_ms=budget_ms);reason=p['reason'];v=p['candidate']
                    if v is not None:
                        (_,kind),_,opts=layout(view);states={k:State(s) for k,s in p['checks'].items()}
                        derived=canonical(verify_options(states,kind),kind,opts)
                        ids=set(p.get('source_ids',[]));used=set(i for st in p.get('steps',[]) for i in st.get('source',{}).get('block_ids',[]))
                        matched=set(self.binding.get('matched_blocks',()))-set(self.binding.get('mismatched_blocks',()))
                        if derived!=v or list(states)!=list(opts) or not ids or ids!=used or not ids<=matched or p['raw_sha256']!=raw_id(view) or p['automatic_answer_allowed'] is not False or p['model_calls']!=0 or not math.isfinite(p['latency_ms']) or p['latency_ms']>=budget_ms:
                            raise RuntimeError('invalid proof contract')
                        if self.mode=='trial' and allow_trial:
                            if self.native_check is None:raise RuntimeError('native unavailable')
                            policy=self.native_check(view,v)
                            if (time.perf_counter()-t)*1000<budget_ms+100:
                                r=response(view,v,time.perf_counter()-t,policy);r.update(route='DEV52_CALC',solver_rule='dev52_'+p['grammar'])
                            else:v=None;reason='native_budget'
        except Exception as ex:self.tripped=True;v=None;reason='circuit_breaker:'+type(ex).__name__
        self.counts[reason]=self.counts.get(reason,0)+1
        self.last={'reason':reason,'candidate':v,'eligible':v is not None,'served':r is not None,'mode':self.mode,'circuit_open':self.tripped,'proof':p,'gate_ms':(time.perf_counter()-t)*1000,'raw_sha256':raw_id(view)}
        return r
