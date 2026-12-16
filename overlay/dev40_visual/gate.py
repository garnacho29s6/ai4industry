"""Opt-in trial wrapper. No caller-provided proof, image IDs, or answer keys."""
import time,re,math
from .planner import VisualPlanner
from sample_parser import split_sample
from dev30_shadow.integration import canonical,raw_id
from fullbook.compiler.constraints import State
from fullbook.compiler.matching import verify_options

def authorize(raw,p,planner):
    """Recheck proof identity and every option; does not independently prove semantics."""
    try:
        if p.get('raw_sha256')!=raw_id(raw) or p.get('route')!='DEV40_VISUAL_SHADOW' or p.get('automatic_answer_allowed') is not False or type(p.get('model_calls')) is not int or p['model_calls']!=0 or p.get('reason') is not None:return None
        ms=p['latency_ms']
        if type(ms) not in (int,float) or not math.isfinite(ms) or not 0<=ms<80:return None
        (_,kind),_,opts=split_sample(raw);asset=p['asset'];checks=p['checks'];ids=p['proof_ids']
        if asset not in planner.bound or type(ids) is not list or not ids or len(set(ids))!=len(ids) or list(checks)!=list(opts):return None
        used=set();states={}
        for k,c in checks.items():
            states[k]=State(c['state']);ev=c['evidence']
            if states[k]==State.UNKNOWN or not ev:return None
            for e in ev:
                rid=e['record']
                if rid not in ids or planner.rows[rid]['asset_id']!=asset or e!=planner.evidence(rid):return None
                used.add(rid)
        if used!=set(ids):return None
        v=canonical(verify_options(states,kind),kind,opts)
        return v if v is not None and v==p['candidate'] else None
    except (ValueError,TypeError,AttributeError,KeyError):return None

class VisualGate:
    def __init__(self,planner,mode='shadow',native=None):
        self.planner=planner;self.mode=mode if mode in ('off','shadow','trial') else 'off';self.native=native;self.tripped=False;self.last=None
    def run(self,raw,fallback):
        t=time.perf_counter();p=None;served=False;reason='off' if self.mode=='off' else 'no_explicit_figure_layout';v=None
        # Cheap anchored lexical route: nonvisual text incurs no visual planner work.
        if self.mode!='off' and not self.tripped and isinstance(raw,str) and re.search(r'(?im)^\s*(?:theo|trong) hình \d{1,2}\.\d{1,2},',raw):
            try:
                p=self.planner.inspect(raw);reason=p['reason'];v=authorize(raw,p,self.planner)
                if p['candidate'] is not None and v is None:reason='proof_rejected'
                if v is not None and self.mode=='trial':
                    if self.native is None:raise RuntimeError('native parser unavailable')
                    policy=self.native(raw,v)
                    if (time.perf_counter()-t)*1000>=200:reason='total_budget'
                    else:
                        (_,kind),_,opts=split_sample(raw);label=','.join(v)
                        if canonical(label,kind,opts)!=v:raise ValueError('answer contract')
                        if kind=='true_false':ans='Đ' if v=='A' else 'S';label='True' if v=='A' else 'False'
                        else:ans=label
                        r={'valid':True,'answer':ans,'canonical_answer':label,'route':'DEV40_VISUAL','method':'symbolic_visual_verified','solver_rule':'dev40_exact_figure','visual_tokens':0,'image_assets':[],'visual_evidence_assets':[p['asset']],'seconds':time.perf_counter()-t,'parser_policy':policy.get('parser_policy','structured_native_preflight'),'tii_effective_mode':policy.get('tii_effective_mode'),'tii_guard_agreement':policy.get('tii_guard_agreement')}
                        self.last={'proof':p,'served':True,'eligible':True,'mode':self.mode,'reason':'eligible','gate_ms':(time.perf_counter()-t)*1000,'circuit_open':self.tripped};return r
            except Exception:
                self.tripped=True;reason='circuit_breaker'
        elif self.tripped:reason='circuit_open'
        self.last={'proof':p,'served':False,'eligible':v is not None and not self.tripped,'mode':self.mode,'reason':reason,'gate_ms':(time.perf_counter()-t)*1000,'circuit_open':self.tripped}
        return fallback(raw)
