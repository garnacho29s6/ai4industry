"""DEV3.4 conservative text gate. Trial-only; no user-controlled proof/binding.
The native CALC/vision and baseline remain untouched. No encoder calls.
"""
import math,re,time,unicodedata
from .integration import raw_id,canonical
from fullbook.bridge import blocks
from fullbook.compiler.contract import records
from fullbook.compiler.matching import verify_options
from fullbook.compiler.constraints import State
from sample_parser import split_sample

ROUTES=frozenset(('structured_logic','retrieval_to_plan','proposition32'))
VISUAL=re.compile(r'\b(?:hình|ảnh|sơ đồ|đồ thị|biểu đồ|hình vẽ|bảng|table|figure|diagram|image|chart)\b|\b(?:bên dưới|bên trên|sau đây|trên đây)\s*(?:hình|ảnh)|\|[^\n]+\|',re.I)

def norm(x):return ' '.join(unicodedata.normalize('NFC',x).casefold().split())

def layout(raw):
    if type(raw) is not str or not 0<len(raw)<=3000:return None
    try:item=split_sample(raw)
    except (ValueError,TypeError):return None
    if not item:return None
    (_,kind),stem,opts=item
    if not 2<=len(opts)<=4 or len({norm(v) for v in opts.values()})!=len(opts):return None
    if kind=='true_false' and {k:norm(v) for k,v in opts.items()}!={'A':'đúng','B':'sai'}:return None
    if any(VISUAL.search(norm(x)) for x in [stem,*opts.values()]):return None
    if any(x in raw for x in ('ZzQstemV222Zz','ZzQoption')):return None
    return item

def authorize(raw,proof,binding):
    """Recheck every option and record identity; trusted compiler output only.
    Does not prove semantic equivalence anew; gate is not independent QA.
    """
    try:
        item=layout(raw)
        if not item:return None,'layout_or_visual'
        (_,kind),_,opts=item
        if proof.get('raw_sha256')!=raw_id(raw) or proof.get('route') not in ROUTES:return None,'route_or_identity'
        if proof.get('reason') is not None or proof.get('automatic_answer_allowed') is not False or type(proof.get('model_calls')) is not int or proof['model_calls']!=0:return None,'proof_policy'
        ms=proof.get('latency_ms');
        if type(ms) not in (float,int) or not math.isfinite(ms) or not 0<=ms<200:return None,'proof_budget'
        ids=proof.get('proof_ids');checks=proof.get('checks')
        if type(ids) is not list or not ids or len(ids)!=len(set(ids)) or not all(type(i) is str and i.startswith('relationships:') for i in ids):return None,'non_text_relationship'
        if type(checks) is not dict or list(checks)!=list(opts):return None,'missing_option'
        matched=set(binding['matched_blocks'])-set(binding['mismatched_blocks']);used=set();states={}
        rel=records('relationships');bank=blocks()
        for k,c in checks.items():
            states[k]=State(c['state'])
            if states[k] not in (State.PASS,State.FAIL):return None,'unknown_option'
            ev=c.get('evidence')
            if ev is None and 'record' in c:ev=[c]
            if type(ev) is not list or not ev:return None,'missing_evidence'
            for e in ev:
                rid=e.get('record') or ('relationships:'+e['id'] if e.get('kind')=='relationships' else None)
                if rid not in ids:return None,'evidence_identity'
                row=rel[rid.split(':',1)[1]];source=row['source'];bs=set(source['block_ids'])
                if not bs or not bs<=matched or row.get('asset_id') or row.get('contradiction'):return None,'source_or_visual'
                if row.get('verification_status')!='reviewed_against_KB_transcription':return None,'unreviewed_relation'
                supplied={e['block']} if 'block' in e else set(e.get('source',{}).get('block_ids',[]))
                if supplied!=bs or not bs<=bank.keys():return None,'source_identity'
                if 'witness' in e and (not e['witness'] or any(e['witness'] not in bank[b]['text'] for b in supplied)):return None,'witness'
                used.add(rid)
        if used!=set(ids):return None,'unused_proof'
        v=canonical(verify_options(states,kind),kind,opts)
        if v is None or v!=proof['candidate']:return None,'selection'
        return v,'eligible'
    except Exception:return None,'invalid_proof'

def response(raw,v,seconds,policy=None):
    (_,kind),_,opts=layout(raw)
    if canonical(','.join(v),kind,opts)!=v:raise ValueError('invalid gate response')
    ans=','.join(v);native=ans
    if kind=='true_false':ans='Đ' if v=='A' else 'S';native='True' if v=='A' else 'False'
    policy=policy or {}
    return {'valid':True,'answer':ans,'canonical_answer':native,'route':'DEV34_TEXT','method':'symbolic_verified','solver_rule':'dev34_guarded_trial','visual_tokens':0,'image_assets':[],'seconds':seconds,'parser_policy':policy.get('parser_policy','structured_native_preflight'),'tii_effective_mode':policy.get('tii_effective_mode'),'tii_guard_agreement':policy.get('tii_guard_agreement')}

class ReliabilityGate:
    def __init__(self,shadow,mode='shadow',native_check=None):
        self.shadow=shadow;self.mode=mode if mode in ('off','shadow','trial') else 'off';self.native_check=native_check;self.tripped=False;self.counts={};self.last=None
    def run(self,raw,fallback):
        start=time.perf_counter();reason='off';v=None;proof=None
        if self.mode!='off' and not self.tripped:
            try:
                if layout(raw):
                    proof=self.shadow.inspect(raw);v,reason=authorize(raw,proof,self.shadow.binding)
                else:reason='layout_or_visual'
                if v is not None and self.mode=='trial':
                    if self.native_check is None:raise RuntimeError('native parser unavailable')
                    policy=self.native_check(raw,v)
                    if time.perf_counter()-start>=.3:v=None;reason='total_budget'
                    else:
                        result=response(raw,v,time.perf_counter()-start,policy)
                        self.record(reason,proof,v,True,start);return result
            except Exception:
                self.tripped=True;v=None;reason='circuit_breaker'
        elif self.tripped:reason='circuit_open'
        self.record(reason,proof,v,False,start)
        return fallback(raw)
    def record(self,reason,proof,v,served,start):
        self.counts[reason]=self.counts.get(reason,0)+1
        self.last={'reason':reason,'eligible':v is not None,'candidate':v,'served':served,'proof':proof,'gate_ms':(time.perf_counter()-start)*1000,'circuit_open':self.tripped,'mode':self.mode}
