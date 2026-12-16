"""Read-only review layer for remaining facts and direct logical propositions.
No automatic authorization; explicit record/scope/conditions and caller source binding required.
No natural-language compiler, no model output interpreted as proof, no global quarantine release.
"""
import copy,hashlib,json,math,time
from pathlib import Path
from fractions import Fraction as F
from fullbook.bridge import BASE,blocks,SOURCE_HASH,verify_bank
from fullbook.compiler.contract import records
from fullbook.compiler.constraints import State,compare,negate,all_of,any_of
from fullbook.compiler.universal_reasoner import intersect,empty
from .verified297 import UNITS,number,target,bound_state
from .audit296 import digest,source_check
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='d9e7f53a0a1fb6cc0d3c0fd2b7ed1c122200170a2eea2fabf89e715c673f199a'
SCALES=UNITS|{'diameter_um':{'μm':F(1),'µm':F(1),'um':F(1),'mm':F(1000),'m':F(10**6)},'frequency_mhz':{'MHz':F(1),'GHz':F(1000),'kHz':F(1,1000),'Hz':F(1,10**6)},'bits':{'bit':F(1),'byte':F(8)},'bytes':{'byte':F(1),'bit':F(1,8)},'resistance_ohm':{'Ω':F(1),'ohm':F(1),'kΩ':F(1000)}}
DISCRETE={'count','bits','bytes'};OPS={'eq','ne','lt','le','gt','ge'}
KEYS={'id','kind','entity','attribute','scope','conditions','mode','dimension','op','value','unit'}
def parse(dim,value,unit):
    if dim=='literal':
        if unit is not None or type(value) is not str or not 0<len(value)<=400:raise ValueError('literal shape')
        return value
    if type(unit)is not str or unit not in SCALES[dim]:raise ValueError('wrong dimension')
    v=number(value)*SCALES[dim][unit]
    if v<0 or (dim in DISCRETE and v.denominator!=1):raise ValueError('invalid quantity')
    return v

def within_range(lo,hi,op,v):
    if op=='member':return State.PASS if lo<=v<=hi else State.FAIL
    if op=='not_member':return negate(within_range(lo,hi,'member',v))
    if op=='ne':return negate(within_range(lo,hi,'eq',v))
    domain=(lo,True,hi,True);i=intersect(domain,target(op,v))
    return State.PASS if i==domain else State.FAIL if empty(i) else State.UNKNOWN

def make_claim(e,op=None,value=None,unit=None):
    dim=e['dimension'];v=e['value'];op=op or ('member' if e['mode']=='domain' else e['relation'])
    return {k:copy.deepcopy(e[k]) for k in KEYS-{'op','value','unit'}}|{'op':op,'value':(v[0] if isinstance(v,list) else v) if value is None else value,'unit':(None if dim=='literal' else next(iter(SCALES[dim]))) if unit is None else unit}

class CompletedKnowledge:
    def __init__(self):
        verify_bank();raw=(HERE/'review_manifest299.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=MANIFEST_SHA:raise ValueError('review manifest hash')
        m=json.loads(raw)
        if m['source_pdf_sha256']!=SOURCE_HASH:raise ValueError('source identity')
        self._entries={(e['kind'],e['id']):e for e in m['entries']};self._pages={}
        if len(self._entries)!=len(m['entries']):raise ValueError('duplicate review ID')
        for e in self._entries.values():self._integrity(e,True)
    @property
    def entries(self):return copy.deepcopy(list(self._entries.values()))
    def _integrity(self,e,check_pages=False):
        r=records(e['kind'])[e['id']];s=r['source']
        if r.get('automatic_answer_allowed') is not False or e['automatic_answer_allowed'] is not False or r.get('contradiction') or digest(r)!=e['record_sha256'] or s!=e['source'] or not source_check(s):raise ValueError('record/source identity')
        if set(s['block_ids'])!=set(e['block_hashes']) or any(digest(blocks()[b])!=h for b,h in e['block_hashes'].items()):raise ValueError('block identity')
        if set(e['page_hashes'])!={str(p) for p in s['pdf_pages']}:raise ValueError('page set')
        if check_pages:
            for p,h in e['page_hashes'].items():
                if p not in self._pages:
                    path=BASE/'evidence_pages'/f'pdf_{p}.png'
                    if not path.is_file():path=HERE/'evidence'/f'pdf_{p}.png'
                    self._pages[p]=hashlib.sha256(path.read_bytes()).hexdigest()
                if self._pages[p]!=h:raise ValueError('page identity')
        if 'cell' in e:
            c=records('table_cells')[e['cell']['id']];coord=r['table_cell'];expected=f"{coord['table_id']}:{coord['row_index_0based']}:{coord['column_index_0based']}"
            if e['mode']!='reported' or e['cell']['id']!=expected or digest(c)!=e['cell']['sha256'] or c['source']!=s or c['value']!=r['value'] or c['automatic_answer_allowed'] is not False or c['review_status'] not in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed'):raise ValueError('cell identity')
        if e['kind']=='relationships' and (e['mode']!='edge' or r.get('asset_id') or r.get('exceptions') or r.get('polarity') not in ('positive_relation','negative_relation') or e['polarity']!=r['polarity'] or r['object']!=e['value']):raise ValueError('edge policy')
        return r
    def _atom(self,c,binding,deadline,pool):
        if time.monotonic()>=deadline or type(c)is not dict or set(c)!=KEYS:raise ValueError('shape or budget')
        if any(type(c[k])is not str or not 0<len(c[k])<=400 for k in ('kind','id','entity','attribute','scope','mode','dimension','op')):raise ValueError('identity shape')
        e=self._entries.get((c['kind'],c['id']))
        if e is None:raise ValueError('unreviewed record')
        for k in ('entity','attribute','scope','conditions','mode','dimension'):
            if c[k]!=e[k]:raise ValueError('scope, condition or semantic mode mismatch: '+k)
        r=self._integrity(e);s=e['source'];bid=set(s['block_ids'])
        if type(binding) is not dict or any(type(binding.get(k,())) not in (set,frozenset,list,tuple) for k in ('matched_blocks','mismatched_blocks')):raise ValueError('binding shape')
        if pool is not None and type(pool) not in (set,frozenset,list,tuple):raise ValueError('pool shape')
        if not bid<=set(binding.get('matched_blocks',())) or bid&set(binding.get('mismatched_blocks',())):raise ValueError('unbound source')
        if pool is not None and e['kind']+':'+e['id'] not in pool:raise ValueError('missing retrieved record')
        op=c['op'];mode=e['mode'];dim=e['dimension'];v=parse(dim,c['value'],c['unit']);w=e['value']
        if mode=='edge':
            # Predicate "excludes" already states a negative relation; do NOT invert it again.
            if v!=w or op not in ('eq','ne'):raise ValueError('open-world relation')
            state=State.PASS if op=='eq' else State.FAIL
        elif dim=='literal':
            if op not in ('eq','ne'):raise ValueError('literal operator')
            # Literal is exact reported label, not semantic synonym resolution.
            state=State.PASS if (v==w)==(op=='eq') else State.FAIL
        elif mode=='domain':
            if op not in OPS|{'member','not_member'}:raise ValueError('domain operator')
            state=within_range(number(w[0]),number(w[1]),op,v)
        elif mode=='bound':
            if op not in OPS:raise ValueError('membership not proven by a bound')
            state=bound_state(e['relation'],number(w),op,v)
        elif mode in ('reported','example','exact'):
            if op not in OPS:raise ValueError('scalar operator')
            state=compare(number(w),op,v)
        else:raise ValueError('unsupported mode')
        return state,{'id':e['id'],'kind':e['kind'],'source':s,'scope':e['scope'],'conditions':e['conditions'],'mode':mode,'relation':e['relation'],'value':w,'dimension':dim,'note':e['note'],'record_sha256':e['record_sha256'],'state':state.value}
    def _deadline(self,budget):
        if type(budget) not in (int,float) or not math.isfinite(budget):raise ValueError('budget')
        return time.monotonic()+min(max(budget,0),200)/1000
    def evaluate(self,c,binding,*,pool=None,budget_ms=80):
        t=time.monotonic();out={'state':'UNKNOWN','reason':None,'evidence':[],'automatic_answer_allowed':False}
        try:
            deadline=self._deadline(budget_ms);state,proof=self._atom(c,binding,deadline,pool)
            if time.monotonic()>=deadline:raise ValueError('budget')
            out.update(state=state.value,evidence=[proof],reason=None if state!=State.UNKNOWN else 'not entailed or refuted')
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as e:out['reason']=str(e)[:180]
        out['latency_ms']=(time.monotonic()-t)*1000;return out
    def logic(self,expr,binding,*,pool=None,budget_ms=80):
        t=time.monotonic();out={'state':'UNKNOWN','reason':None,'evidence':[],'automatic_answer_allowed':False};proofs=[];n=0
        try:
            deadline=self._deadline(budget_ms)
            def walk(x,depth):
                nonlocal n
                n+=1
                if n>24 or depth>4 or time.monotonic()>=deadline or type(x)is not dict:raise ValueError('logic shape/budget')
                op=x.get('op')
                if op=='atom' and set(x)=={'op','claim'}:
                    state,p=self._atom(x['claim'],binding,deadline,pool);proofs.append(p);return state
                if op=='not' and set(x)=={'op','child'}:return negate(walk(x['child'],depth+1))
                if op in ('and','or') and set(x)=={'op','children'} and type(x['children'])is list and 2<=len(x['children'])<=4:
                    states=[walk(c,depth+1) for c in x['children']]
                    return (all_of if op=='and' else any_of)(states)
                raise ValueError('invalid logical operator')
            s=walk(expr,0)
            if time.monotonic()>=deadline:raise ValueError('budget')
            out.update(state=s.value,evidence=proofs)
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as e:out['reason']=str(e)[:180]
        out['latency_ms']=(time.monotonic()-t)*1000;return out
    def options(self,opts,binding,*,pool=None,negative=False,kind='single_choice',budget_ms=200):
        t=time.monotonic();out={'candidate':None,'checks':{},'automatic_answer_allowed':False}
        try:
            deadline=self._deadline(budget_ms)
            if type(opts)is not dict or not 2<=len(opts)<=4 or set(opts)!=set('ABCD'[:len(opts)]) or type(negative)is not bool or kind not in ('single_choice','multi_answer'):raise ValueError('option shape')
            def signature(c):
                return digest({k:v for k,v in c.items() if k not in ('value','unit')}|{'canonical_value':str(parse(c['dimension'],c['value'],c['unit']))})
            if len({signature(c) for c in opts.values()})!=len(opts):raise ValueError('duplicate option')
            for k,c in sorted(opts.items()):out['checks'][k]=self.evaluate(c,binding,pool=pool,budget_ms=max(0,(deadline-time.monotonic())*1000))
            if any(r['state']=='UNKNOWN' for r in out['checks'].values()) or time.monotonic()>=deadline:return out
            chosen=[k for k,r in out['checks'].items() if r['state']==('FAIL' if negative else 'PASS')]
            # semantic duplicate selected options must not create a single-choice candidate.
            if chosen and (kind=='multi_answer' or len(chosen)==1):out['candidate']=','.join(chosen)
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError):pass
        return out
