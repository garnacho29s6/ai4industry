"""Read-only, source-scoped typed review layer. Structured claims only.
Does not authorize automatic answers, rewrite the existing graph or infer missing context.
"""
import hashlib,json,re,time
from collections import defaultdict
from pathlib import Path
from fractions import Fraction as F
from fullbook.bridge import BASE,blocks,SOURCE_HASH,verify_bank
from fullbook.compiler.contract import records
from fullbook.compiler.universal_knowledge import knowledge,eligible
from fullbook.compiler.text_reasoning import issue_pages
from fullbook.compiler.universal_reasoner import intersect,empty
from fullbook.compiler.constraints import State,compare,negate
from fullbook.compiler.matching import verify_options
from .audit296 import digest,source_check
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='cebc20c32827943a79a7e149b8ebafededc3a93d57368182d185ab41763797ee'
UNITS={
 'area_mm2':{'mm²':F(1),'mm^2':F(1),'cm²':F(100),'m²':F(10**6)},
 'diameter_mm':{'mm':F(1),'cm':F(10),'m':F(1000),'μm':F(1,1000),'µm':F(1,1000),'um':F(1,1000)},
 'distance_m':{'m':F(1),'km':F(1000),'cm':F(1,100),'mm':F(1,1000)},
 'resistance_ohm_per_m':{'Ω/m':F(1),'ohm/m':F(1),'Ω/km':F(1,1000),'kΩ/km':F(1)},
 'capacitance_pf':{'pF':F(1),'nF':F(1000),'μF':F(10**6),'µF':F(10**6),'F':F(10**12)},
 'current_ma':{'mA':F(1),'A':F(1000)},
 'power_w':{'W':F(1),'mW':F(1,1000),'kW':F(1000)},
 'voltage_v':{'V':F(1),'mV':F(1,1000)},
 'rate_kbit_s':{'kbit/s':F(1),'bit/s':F(1,1000),'Mbit/s':F(1000)},
 'bipolar_voltage_v':{'V':F(1),'mV':F(1,1000)},
 'bipolar_current_ma':{'mA':F(1),'A':F(1000)},
 'bit_time_ratio':{'bit_time':F(1),'percent_bit_time':F(1,100)},
 'character_time_ratio':{'character_time':F(1),'thời gian ký tự':F(1)},
 'load_ul':{'UL':F(1),'tải đơn vị':F(1)},'count':{'count':F(1)},
}
OPS={'eq','ne','lt','le','gt','ge'}
def number(x):
    # Explicit typed decimal notation only. No exponent, thousands separators or floats.
    if type(x) is not str or not re.fullmatch(r'[+-]?\d{1,12}(?:[.,]\d{1,12})?',x):raise ValueError('decimal syntax')
    return F(x.replace(',','.'))
def parse(dim,value,unit):
    if dim=='literal':
        if unit is not None or type(value)is not str or not 0<len(value)<=400:raise ValueError('literal type')
        return value
    if unit not in UNITS[dim]:raise ValueError('unit mismatch')
    if dim.startswith('bipolar_'):
        if type(value)is not str or not value.startswith('±'):raise ValueError('explicit bipolar notation required')
        value=value[1:]
        if not re.fullmatch(r'\d+(?:[.,]\d+)?',value):raise ValueError('invalid bipolar magnitude')
    n=number(value)*UNITS[dim][unit]
    if dim=='count' and (n.denominator!=1 or n<0):raise ValueError('count')
    if dim!='voltage_v' and n<0:raise ValueError('negative quantity')
    return n

def target(op,v):
    return {'eq':(v,True,v,True),'lt':(None,False,v,False),'le':(None,False,v,True),'gt':(v,False,None,False),'ge':(v,True,None,False)}.get(op)
def bound_state(rel,limit,op,v):
    domain=target(rel,limit)
    if op=='ne':return negate(bound_state(rel,limit,'eq',v))
    t=target(op,v);i=intersect(domain,t)
    return State.PASS if i==domain else State.FAIL if empty(i) else State.UNKNOWN

def key(entity,attribute,scope,context):
    if any(type(s)is not str or not 0<len(s)<=400 for s in (entity,attribute,scope)):raise ValueError('identity')
    if type(context)is not dict or len(context)>12 or any(type(k)is not str or type(v)is not str or not 0<len(k)<=400 or not 0<len(v)<=400 for k,v in context.items()):raise ValueError('context')
    ctx=dict(context)
    # Rate context only normalizes decimal representation, not guesses or conversions.
    if 'rate_kbit_s' in ctx:ctx['rate_kbit_s']=str(number(ctx['rate_kbit_s']))
    return entity,attribute,scope,tuple(sorted(ctx.items()))

class VerifiedKnowledge:
    def __init__(self):
        verify_bank(); p=HERE/'review_manifest297.json';raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=MANIFEST_SHA:raise ValueError('review manifest identity')
        data=json.loads(raw);assert data['source_pdf_sha256']==SOURCE_HASH
        self.entries=data['entries'];self.index=defaultdict(list);self.kb=knowledge();self.block=blocks();self.checked_pages={}
        for e in self.entries:
            self._integrity(e)
            self.index[key(e['entity'],e['attribute'],e['scope'],e['context'])].append(e)
        if any(len(v)!=1 for v in self.index.values()):raise ValueError('ambiguous review keys')
    def _integrity(self,e):
        r=records(e['kind'])[e['id']];s=r['source']
        if digest(r)!=e['record_sha256'] or s!=e['source'] or r.get('automatic_answer_allowed') is not False or r.get('contradiction') or e['automatic_answer_allowed'] is not False or not source_check(s):raise ValueError('review identity or policy')
        issue=bool(set(s['pdf_pages'])&issue_pages());local=e.get('local_table_review')
        if issue:
            c=r.get('table_cell')
            if not local or e['mode']!='reported' or e['kind']!='facts' or not c or c['table_id'] not in ('table_b00634','table_b00637','table_b00640') or s['pdf_pages'] not in ([114],[115]):raise ValueError('page quarantine')
            cid=f"{c['table_id']}:{c['row_index_0based']}:{c['column_index_0based']}";cell=records('table_cells')[cid]
            if local!={'cell_id':cid,'cell_sha256':digest(cell),'policy':'reported_only_not_page_release'} or cell['automatic_answer_allowed'] is not False or cell['source']!=s or cell['value']!=r['value'] or cell['review_status'] not in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed'):raise ValueError('local cell identity')
        elif local:raise ValueError('unexpected local exception')
        if set(e['block_hashes'])!=set(s['block_ids']) or any(digest(self.block[i])!=h for i,h in e['block_hashes'].items()):raise ValueError('block identity')
        if set(e['page_hashes'])!={str(p) for p in s['pdf_pages']}:raise ValueError('page set')
        for p,h in e['page_hashes'].items():
            if p not in self.checked_pages:self.checked_pages[p]=hashlib.sha256((BASE/'evidence_pages'/f'pdf_{p}.png').read_bytes()).hexdigest()
            if self.checked_pages[p]!=h:raise ValueError('page identity')
        if e['mode']=='edge' and (r.get('polarity')!='positive_relation' or r.get('exceptions')):raise ValueError('edge polarity or exception')
        return r
    def evaluate(self,claim,binding,budget_ms=80):
        t=time.monotonic();deadline=t+min(max(budget_ms,0),200)/1000
        out={'state':'UNKNOWN','reason':None,'evidence':[],'automatic_answer_allowed':False,'scope':'offline structured proof'}
        try:
            if type(claim)is not dict or set(claim)!={'entity','attribute','scope','context','dimension','mode','op','value','unit'} or time.monotonic()>=deadline:raise ValueError('claim shape or budget')
            es=self.index.get(key(claim['entity'],claim['attribute'],claim['scope'],claim['context']),[])
            if len(es)!=1:raise ValueError('unknown or ambiguous scoped attribute')
            e=es[0];r=self._integrity(e);src=e['source']
            if not set(src['block_ids'])<=set(binding.get('matched_blocks',())) or set(src['block_ids'])&set(binding.get('mismatched_blocks',())):raise ValueError('unbound source')
            if (r.get('table_cell') or e['kind']=='relationships') and not e.get('local_table_review'):
                if not eligible(self.kb.rows[(e['kind'],e['id'])],binding):raise ValueError('legacy source gate')
            if claim['mode']!=e['mode'] or claim['dimension']!=e['dimension'] or claim['op'] not in OPS:raise ValueError('mode, dimension or operator mismatch')
            v=parse(e['dimension'],claim['value'],claim['unit']);op=claim['op']
            if e['mode']=='edge':
                # Negation is valid ONLY for the same explicitly proven relation/object.
                if v!=e['value'] or op not in ('eq','ne'):raise ValueError('open world relation')
                state=State.PASS if op=='eq' else State.FAIL
            elif e['dimension']=='literal':
                if op not in ('eq','ne'):raise ValueError('literal operator')
                state=State.PASS if (v==e['value'])==(op=='eq') else State.FAIL
            elif e['mode']=='reported':
                if e['dimension'].startswith('bipolar_') and op not in ('eq','ne'):raise ValueError('bipolar notation not an ordered scalar')
                state=compare(number(e['value']),op,v)
            elif e['mode']=='bound':state=bound_state(e['relation'],number(e['value']),op,v)
            else:raise ValueError('unknown mode')
            if time.monotonic()>=deadline:raise ValueError('budget')
            out.update(state=state.value,reason=None if state!=State.UNKNOWN else 'bound does not establish claim',evidence=[{'record_id':e['id'],'kind':e['kind'],'source':src,'context':e['context'],'mode':e['mode'],'relation':e['relation'],'reviewed_value':e['value'],'dimension':e['dimension'],'note':e['note'],'record_sha256':e['record_sha256'],'local_table_review':e.get('local_table_review')}])
        except (ValueError,KeyError,TypeError,ArithmeticError,AttributeError) as err:out['reason']=str(err)[:180]
        finally:out['latency_ms']=(time.monotonic()-t)*1000
        return out
    def options(self,options,binding,kind='single_choice',negative=False,budget_ms=200):
        t=time.monotonic();out={'candidate':None,'checks':{},'automatic_answer_allowed':False}
        if type(options)is not dict or not 2<=len(options)<=4 or set(options)!=set('ABCD'[:len(options)]) or kind not in ('single_choice','multi_answer') or type(negative)is not bool:return out
        try:
            if len({digest(c) for c in options.values()})!=len(options):return out
        except (TypeError,ValueError):return out
        for label,c in sorted(options.items()):out['checks'][label]=self.evaluate(c,binding,max(0,budget_ms-(time.monotonic()-t)*1000))
        ss={k:State(v['state']) for k,v in out['checks'].items()}
        if negative:ss={k:negate(v) for k,v in ss.items()}
        if time.monotonic()-t<budget_ms/1000:out['candidate']=verify_options(ss,kind)
        return out
