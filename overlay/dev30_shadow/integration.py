"""Read-only runtime integration; no baseline answer mutation or model calls."""
import hashlib,json,math,time,re,threading,os
from .audit296 import audit
from .global296 import catalogue,fingerprint
from .unified299p import UnifiedPlanner
from .hybrid298 import CATALOGUE_SHA
from fullbook.bridge import blocks
from sample_parser import split_sample

def raw_id(raw):return hashlib.sha256(raw.encode('utf-8')).hexdigest()

def canonical(value,kind,labels):
    if kind=='true_false':
        if isinstance(value,bool):return 'A' if value else 'B'
        if isinstance(value,str):return {'true':'A','false':'B','đúng':'A','sai':'B','a':'A','b':'B'}.get(value.strip().casefold())
        return None
    if isinstance(value,list):value=','.join(value) if all(isinstance(x,str) for x in value) else ''
    if not isinstance(value,str) or not re.fullmatch(r'[A-D](?:[ ,;/]+[A-D])*',value.strip().upper()):return None
    x=re.findall('[A-D]',value.upper())
    if len(set(x))!=len(x) or not set(x)<=set(labels) or (kind=='single_choice' and len(x)!=1) or (kind=='multi_answer' and len(x)<2):return None
    return ''.join(sorted(x))

class RuntimeShadow:
    def __init__(self,binding,enable_r2p=None,enable_prop=None):
        if not isinstance(binding,dict) or not binding.get('matched_blocks'):raise ValueError('runtime source binding unavailable')
        self.binding={k:frozenset(binding.get(k,())) for k in ('matched_blocks','mismatched_blocks','matched_assets','mismatched_assets','conflicting_assets')}
        if not self.binding['matched_blocks']<=set(blocks()):raise ValueError('unknown runtime block')
        self.binding['matched_blocks']-=self.binding['mismatched_blocks']
        if not self.binding['matched_blocks']:raise ValueError('no trusted blocks')
        t=time.monotonic();rows,*_=audit();cards=catalogue(rows)
        if fingerprint(cards)!=CATALOGUE_SHA:raise ValueError('catalogue mismatch')
        self.planner=UnifiedPlanner(cards);self.lock=threading.Lock()
        self.r2p=None
        if enable_r2p is None:enable_r2p=os.getenv('AI4I_DEV31_R2P','off')=='on'
        if enable_r2p:
            from .retrieval31 import RetrievalToPlan
            self.r2p=RetrievalToPlan(self.planner)
        self.prop=None
        if enable_prop is None:enable_prop=os.getenv("AI4I_DEV32_PROP","off")=="on"
        if enable_prop:
            if self.r2p is None:raise ValueError("DEV3.2 requires R2P")
            from .proposition32 import PropositionPlanner
            self.prop=PropositionPlanner(self.planner,self.r2p)
        self.info={'matched_blocks':len(self.binding['matched_blocks']),'mismatched_blocks':len(self.binding['mismatched_blocks']),'catalogue_sha256':CATALOGUE_SHA,'metadata_sha256':fingerprint(self.planner.metadata_cards),'records':len(self.planner.index.ids),'startup_ms':(time.monotonic()-t)*1000,'automatic_answer_allowed':False,'model_calls':0,'r2p_enabled':self.r2p is not None,'prop32_enabled':self.prop is not None}
    def inspect(self,raw,baseline=None):
        t=time.monotonic();cpu_start=time.thread_time();out={'raw_sha256':raw_id(raw),'candidate':None,'reason':None,'route':'abstain','automatic_answer_allowed':False,'model_calls':0,'proof_ids':[],'baseline_prediction':None,'agreement':None,'baseline_unchanged':True}
        try:
            item=split_sample(raw)
            if not item:raise ValueError('unsupported layout')
            (_,kind),stem,opts=item
            if baseline is not None:
                if baseline.get('visual_tokens') or baseline.get('image_assets') or str(baseline.get('route','')).lower() in ('vision','multimodal','image'):raise ValueError('visual route excluded')
                if baseline.get('valid') is True:out['baseline_prediction']=canonical(baseline.get('canonical_answer'),kind,opts)
            if re.search(r'(?i)\b(?:hình|ảnh|sơ đồ)\s*(?:\d|minh họa|bên dưới|sau|trên)',stem):raise ValueError('visual reference excluded')
            # No fixture binding, no model-supplied binding, no ID from retrieval.
            with self.lock:
                r=self.planner.evaluate(raw,self.binding,retrieval=True,budget_ms=200)
                # New proof path is strictly additive; never replace an existing proof.
                if self.r2p is not None and r.get('candidate') is None:
                    remaining=200-(time.monotonic()-t)*1000
                    q=self.r2p.evaluate(raw,self.binding,budget_ms=remaining)
                    out['r2p']={k:v for k,v in q.items() if k!='checks'}
                    if q.get('candidate') is not None:
                        if q.get('automatic_answer_allowed') is not False or q.get('model_calls')!=0:raise ValueError('R2P policy')
                        if not q['proof_ids'] or not set(q['proof_ids'])<=self.r2p.allowed_ids:raise ValueError('R2P identity')
                        r=dict(q,structured_ids=q['proof_ids'],navigation=r.get('navigation'))
                if self.prop is not None and r.get('candidate') is None:
                    q=self.prop.evaluate(raw,self.binding,budget_ms=200-(time.monotonic()-t)*1000)
                    out['prop32']={k:v for k,v in q.items() if k!='checks'}
                    if q.get('candidate') is not None:
                        if q.get('automatic_answer_allowed') is not False or q.get('model_calls')!=0 or not q['proof_ids'] or not set(q['proof_ids'])<=self.prop.allowed_ids:raise ValueError('proposition policy')
                        r=dict(q,structured_ids=q['proof_ids'],navigation=r.get('navigation'))
            if r.get('automatic_answer_allowed') is not False or r.get('model_calls')!=0:raise ValueError('shadow policy')
            v=canonical(r.get('candidate'),kind,opts)
            ids=r.get('structured_ids',[])
            allowed=self.planner.index.ids
            if self.r2p is not None and r.get('route')=='retrieval_to_plan':allowed=self.r2p.allowed_ids
            if self.prop is not None and r.get('route')=='proposition32':allowed=self.prop.allowed_ids
            if v is not None and (not ids or not set(ids)<=allowed):raise ValueError('missing proof identity')
            out.update(candidate=v,reason=r.get('reason'),route=r.get('route','abstain'),proof_ids=ids,checks=r.get('checks',{}),navigation=r.get('navigation'))
            if v is not None and out['baseline_prediction'] is not None:out['agreement']=v==out['baseline_prediction']
        except Exception as e:out.update(candidate=None,reason=type(e).__name__+': '+str(e)[:160])
        out['latency_ms']=(time.monotonic()-t)*1000
        out['thread_cpu_ms']=(time.thread_time()-cpu_start)*1000
        if out['latency_ms']>=200:out.update(candidate=None,agreement=None,reason='shadow budget')
        return out
