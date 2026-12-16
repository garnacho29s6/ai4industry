"""Opt-in native fast path: bounded source-bound calculations, never label guessing.
Only reviewed forward families; keep legacy solver precedence and native parser/TII.
"""
import os,re,time
from fractions import Fraction as F
from .ir import Evidence,ReasoningIR
from .recognition import norm,slot
from .semantic import _alt,fold,compile_semantic
from .units import Q,NUM
from .constraints import State
from .contract import evaluate,records,review_gates
from .matching import match
from ..bridge import source_state

FAMILIES=frozenset(('frame_time','bit_time','prop_delay','nyquist','shannon','frame_plus_propagation'))
_binding=None

def configure(binding):
    global _binding
    _binding=binding

def _lit(p):return '(?i:'+p+')'
def _g(k,p=Q):return '(?P<'+k+'>'+p+')'
# Grammar fragments are independently composable and require full consumption.
SEP=r'\s*(?:[,;.]\s*|\s+(?:và|va|kèm|kem|cộng|cong)\s+)'
END=r'\s*[.;]\s*'
ASK=r'(?i:(?:hãy\s+)?(?:tính|xác định|tìm)\s+)?'
TAIL=r'(?i:\s*(?:là bao nhiêu|bằng bao nhiêu)?\s*\?)'
RATE=_lit(r'tốc độ (?:truyền )?bit\s*(?:=|là)?\s*')+_g('rate')
PAY=_lit(r'(?:phần )?dữ liệu(?: hữu ích)?\s*(?:=|là)?\s*')+_g('payload')
OVER=_lit(r'(?:phần )?phụ trợ\s*(?:=|là)?\s*')+_g('overhead')
LENGTH=_lit(r'(?:chiều dài(?: tuyến| cáp)?|dài|khoảng cách)\s*(?:=|là)?\s*')+_g('length')
SPEED=_lit(r'(?:vận tốc|tốc độ) lan truyền(?: tín hiệu)?\s*(?:=|là)?\s*')+_g('speed')
BW=_lit(r'(?:độ rộng )?băng thông\s*(?:H\s*=|=|là)?\s*')+_g('bandwidth')
LEVEL=_lit(r'(?:số )?mức (?:tín hiệu|trạng thái)(?:\s*X\s*=)?\s*')+_g('levels',NUM)
LEVEL_REV=_g('levels',NUM)+_lit(r'\s+mức (?:tín hiệu|trạng thái)')
SNR=_lit(r'(?:tỷ số công suất tín hiệu trên nhiễu tuyến tính|tỉ số công suất tín hiệu trên nhiễu tuyến tính|S/N tuyến tính|SNR tuyến tính|tỷ số tín hiệu trên nhiễu tuyến tính|tỉ số tín hiệu trên nhiễu tuyến tính)\s*(?:=|là)?\s*')+_g('snr_linear',NUM)
NOISELESS=_g('condition',_lit(r'(?:lý tưởng )?không (?:có )?nhiễu'))
NOISY=_g('condition',_lit(r'có nhiễu'))
CAP=_lit(r'(?:tốc độ (?:truyền )?bit (?:tối đa|cực đại)|dung lượng kênh)')
GAP=_g('condition',_lit(r'(?:chỉ tính thời gian phát\s*[,;]\s*)?(?:không có khoảng nghỉ|không có khoảng lặng|bỏ qua khoảng nghỉ|không tính khoảng nghỉ)'))
TIMEASK=_lit(r'thời gian (?:phát|gửi)(?: cả| toàn bộ| hết)? (?:khung|bản tin)')
PATS=[]
def add(fid,pattern):PATS.append((fid,re.compile(pattern)))
# Single link declarations, optionally introduced with a locative phrase.
link=_lit(r'(?:trên )?(?:một )?(?:đường truyền|liên kết|bus|kênh truyền)\s+(?:có |với )?')
add('bit_time',link+RATE+SEP+ASK+_lit(r'(?:khoảng thời gian (?:dành )?cho một bit|chu kỳ (?:của một )?bit|thời gian (?:của một )?bit)')+TAIL)
# Serialization of two explicitly labelled non-overlapping fields, on one link.
actor=_lit(r'(?:(?:kỹ sư|trạm|thiết bị|bộ phát)\s+)?(?:đưa|phát|gửi|truyền)\s+')
add('frame_time',link+RATE+SEP+actor+PAY+SEP+OVER+_lit(r'(?:\s+lên (?:dây|bus|đường truyền))?')+END+GAP+END+ASK+TIMEASK+TAIL)
# Explicit one-way condition, at front or in the query. No round-trip inference.
add('prop_delay',_g('condition',_lit(r'chỉ xét (?:chiều đi của tín hiệu|một chiều)|không tính chiều về'))+END+_lit(r'(?:một )?(?:tuyến cáp|tuyến|đường truyền|liên kết)\s+')+LENGTH+SEP+SPEED+END+ASK+_lit(r'(?:thời gian|trễ) lan truyền(?: tín hiệu)?(?: một chiều)?')+TAIL)
add('shannon',_lit(r'(?:một )?kênh(?: truyền dẫn| truyền)?\s+')+NOISY+SEP+BW+SEP+SNR+END+_lit(r'(?:theo Shannon\s*,\s*)?')+ASK+CAP+TAIL)
# Explicit one-path additive latency. A specified single link rate is the effective
# serialization rate; "other delays" must be provided (zero may be explicit).
SERIAL=_g('condition',_lit(r'(?:trên|trong) (?:cùng|một) tuyến(?: duy nhất)?\s*,\s*các (?:độ )?trễ nối tiếp gồm thời gian phát và lan truyền một chiều'))
OTHER=_lit(r'(?:tổng (?:các )?(?:độ )?trễ khác|(?:độ )?trễ khác tổng cộng)\s*(?:=|là)?\s*')+_g('other_delay')
add('frame_plus_propagation',SERIAL+END+PAY+SEP+OVER+SEP+RATE+SEP+LENGTH+SEP+SPEED+SEP+OTHER+END+ASK+_lit(r'(?:tổng thời gian đầu cuối|tổng độ trễ đầu cuối|thời gian từ phát bit đầu đến nhận bit cuối)')+TAIL)
# Multiple independently described channel scopes, explicit query selects one.
# Parse both channel bodies; no ignored arbitrary sentence or numeric distractor.
# Supports either scope order, same or different noise condition.
NAME=r'(?:chính|đích|dự phòng|tham chiếu)'
CHAN=re.compile(_lit(r'kênh(?: truyền dẫn| truyền)?\s+')+_g('name',_lit(NAME))+r'\s+'+_g('condition',_lit(r'(?:lý tưởng )?không (?:có )?nhiễu|có nhiễu'))+_lit(r'\s*(?:,\s*|có\s+)')+BW+SEP+r'(?:'+LEVEL+r'|'+LEVEL_REV.replace('?P<levels>','?P<levels_rev>')+r'|'+SNR+r')')
SCOPE_ASK=re.compile(ASK+CAP+_lit(r'\s+của kênh(?: truyền dẫn| truyền)?\s+')+_g('name',_lit(NAME))+TAIL)
ROLES={'payload':'information','overhead':'information','rate':'bit_rate','length':'distance','speed':'speed','bandwidth':'bandwidth','levels':'count','snr_linear':'ratio','other_delay':'time'}

def _ir(stem,fid,m,offset=0,extra=()):
    slots=[];ev=[]
    for k,v in m.groupdict().items():
        if v is None:continue
        a,b=m.span(k);a+=offset;b+=offset
        if k=='condition':ev.append(Evidence(condition='applicability',state='PASS',start=a,end=b,text=stem[a:b]))
        elif k in ROLES or k=='levels_rev':
            role='levels' if k=='levels_rev' else k
            slots.append(slot(stem,role,ROLES[role],a,b))
    return ReasoningIR(stem=stem,formula_id=fid,target='rate' if fid in ('nyquist','shannon') else 'time',entity='target_1',slots=tuple(slots),conditions=tuple(ev)+tuple(extra),route='graph' if fid=='frame_plus_propagation' else 'natural')

def extended(stem):
    stem=norm(stem)
    if len(stem)>1500:return None
    hits=[]
    for fid,p in PATS:
        m=p.fullmatch(stem)
        if m:hits.append(_ir(stem,fid,m))
    parts=list(re.finditer(r'\.\s+',stem))
    if len(parts)==2:
        a,b=parts; p1=CHAN.fullmatch(stem[:a.start()]);p2=CHAN.fullmatch(stem[a.end():b.start()]);q=SCOPE_ASK.fullmatch(stem[b.end():])
        if p1 and p2 and q and fold(p1['name'].casefold())!=fold(p2['name'].casefold()):
            rows=[(p1,0),(p2,a.end())];target=fold(q['name'].casefold());valid=True
            for m,o in rows:
                noisy=fold(m['condition'].casefold())=='co nhieu'
                if noisy!=(m['snr_linear'] is not None):valid=False;break
                # Validate excluded data types too; never consume malformed quantities.
                _ir(stem,'shannon' if noisy else 'nyquist',m,o)
            selected=[(m,o) for m,o in rows if fold(m['name'].casefold())==target]
            if valid and len(selected)==1:
                m,o=selected[0];fid='shannon' if m['snr_linear'] is not None else 'nyquist'
                ev=Evidence(condition='explicit_scope_selection',state='PASS',start=b.end(),end=len(stem),text=stem[b.end():])
                hits.append(_ir(stem,fid,m,o,(ev,)))
    return hits[0] if len(hits)==1 else None

# Independent full-consumption grammar for provenance-prefixed engineering notes.
# The advisory planner is NOT promoted: no arbitrary residual text or heuristic
# semantic flags, and the existing source-bound contract is replayed below.
NOTE=_lit(r'(?:kỹ sư|người vận hành|nhân viên kỹ thuật) ghi (?:vào )?(?:sổ vận hành|sổ kỹ thuật|nhật ký|sổ ghi chép)|(?:thông số|dữ kiện) (?:được )?ghi trên (?:nhãn thiết bị|phiếu kỹ thuật|bảng thông số)|(?:ghi chú|nhật ký) (?:của )?(?:người vận hành|kỹ sư|nhân viên kỹ thuật)|(?:sổ kỹ thuật|sổ vận hành|nhật ký vận hành|phiếu kỹ thuật) ghi')+r'\s*:\s*'
REV_PAY=_g('payload')+_lit(r'\s+(?:phần )?dữ liệu(?: hữu ích)?')
REV_OVER=_g('overhead')+_lit(r'\s+(?:phần )?phụ trợ')
PLAN_PATS=[
 ('frame_time',NOTE+REV_PAY+SEP+REV_OVER+SEP+RATE+SEP+GAP+END+ASK+TIMEASK+TAIL),
 ('frame_time',NOTE+PAY+SEP+OVER+SEP+RATE+SEP+GAP+END+ASK+TIMEASK+TAIL),
 ('bit_time',NOTE+RATE+END+ASK+_lit(r'(?:chu kỳ (?:của một )?bit|thời gian (?:của một )?bit)')+TAIL),
 ('prop_delay',NOTE+LENGTH+SEP+SPEED+SEP+_g('condition',_lit(r'chỉ xét chiều đi(?: của tín hiệu)?|chỉ xét một chiều|không tính chiều về'))+END+ASK+_lit(r'(?:thời gian|trễ) lan truyền(?: tín hiệu)?(?: một chiều)?')+TAIL),
 ('nyquist',NOTE+_g('condition',_lit(r'kênh (?:lý tưởng )?không (?:có )?nhiễu'))+SEP+BW+SEP+LEVEL+END+ASK+CAP+TAIL),
 ('shannon',NOTE+_lit(r'kênh\s+')+NOISY+SEP+BW+SEP+SNR+END+_lit(r'(?:theo Shannon\s*,\s*)?')+ASK+CAP+TAIL),
]
PLAN_PATS=[(fid,re.compile(pattern)) for fid,pattern in PLAN_PATS]
def note_plan(stem):
    stem=norm(stem)
    if len(stem)>1500:return None
    hits=[_ir(stem,fid,m) for fid,p in PLAN_PATS if (m:=p.fullmatch(stem))]
    return hits[0] if len(hits)==1 else None

def proof(ir):
    """Translate only source-bound, full-consumption forward IR into contract IDs.
    Not a blanket conversion of generic applicability to every constraint.
    """
    fid=ir.formula_id;slots={s.role:s for s in ir.slots}; ev=[fold(c.text.casefold()) for c in ir.conditions if c.state=='PASS' and c.text and c.condition=='applicability']
    if fid not in FAMILIES or ir.route not in ('natural','graph'):return {}
    def marker(phrases):return any(x in ev for x in map(fold,phrases))
    def s(role,semantic):return role in slots and slots[role].semantic==semantic and slots[role].entity==ir.entity
    rate=s('rate','bit_rate') and F(slots['rate'].value)>0
    # Explicit role-bearing grammar gives rate/length/fields; domain is replayed separately.
    if fid=='bit_time' and rate and set(slots)=={'rate'}:return {'bit_time:line_rate':State.PASS}
    if fid=='frame_time' and set(slots)=={'payload','overhead','rate'} and rate and s('payload','information') and s('overhead','information'):
        states={'frame_time:complete_frame':State.PASS,'frame_time:line_rate':State.PASS}
        if marker(('không có khoảng nghỉ','không có khoảng lặng','không khoảng nghỉ','bỏ qua khoảng nghỉ','không tính khoảng nghỉ','chỉ tính thời gian phát','chỉ tính thời gian phát, không có khoảng nghỉ','chỉ tính thời gian phát, không có khoảng lặng','chỉ tính thời gian phát; không có khoảng nghỉ','phát liên tục','không có khoảng trống giữa các bit','chỉ tính thời gian đưa bit lên đường truyền')):states['frame_time:gaps_excluded']=State.PASS
        return states
    if fid=='prop_delay' and set(slots)=={'length','speed'} and s('length','distance') and s('speed','speed'):
        states={'prop_delay:signal_speed':State.PASS}
        if marker(('một chiều','lan truyền một chiều','chỉ xét một chiều','không tính chiều về','chỉ xét chiều đi của tín hiệu','chỉ xét chiều đi')):states['prop_delay:one_way']=State.PASS
        return states
    if fid=='nyquist' and set(slots)=={'bandwidth','levels'} and s('bandwidth','bandwidth') and s('levels','count') and marker(('kênh không nhiễu','kênh lý tưởng không nhiễu','kênh lý tưởng không có nhiễu','lý tưởng không nhiễu','lý tưởng không có nhiễu','không nhiễu','không có nhiễu')):return {'nyquist:ideal_noiseless_channel':State.PASS}
    if fid=='shannon' and set(slots)=={'bandwidth','snr_linear'} and s('bandwidth','bandwidth') and s('snr_linear','ratio'):
        states={}
        if marker(('kênh có nhiễu','kênh nhiễu','có nhiễu','nhiễu')):states['shannon:noisy_channel']=State.PASS
        # "S/N" alone is not proof of linear power ratio. Need explicit linear qualifier.
        # Read only the local role prefix, never a different channel's text.
        p=fold(ir.stem[max(0,slots['snr_linear'].start-80):slots['snr_linear'].start].casefold())
        if re.search(r'(?:s/n|snr|(?:ti so|ty so)(?: cong suat)? tin hieu tren nhieu) tuyen tinh\s*(?:=|la)?\s*$',p):states['shannon:snr_linear_ratio']=State.PASS
        return states
    return {}

def _typed(fid,slots):
    r=records('formulas')[fid];args={}
    if set(slots)!=set(r['inputs']):raise ValueError('slot signature')
    for k,p in r['inputs'].items():
        s=slots[k];n=F(s.value)
        if p['datatype']=='integer':
            if n.denominator!=1 or n<0:raise ValueError('invalid integer')
            args[k]=int(n)
        elif p['datatype']=='quantity' and s.unit==p['canonical_unit']:args[k]=[n,s.unit]
        else:raise ValueError('invalid typed port')
    return args

def _run(fid,args,states,entity,binding):
    if fid in review_gates() or any(states.get(k)!=State.PASS for k in records('formulas')[fid]['constraint_ids']):raise ValueError('unproved constraints')
    if fid=='frame_time' and args['payload'][0]+args['overhead'][0]<=0:raise ValueError('empty frame')
    if fid=='prop_delay' and not 0<args['speed'][0]<=300000000:raise ValueError('invalid propagation speed')
    r=evaluate(fid,args,states,entity)
    if not r['ast_crosschecked'] or r['exact_fraction'] is None or source_state(r['evidence'],binding)!='runtime_block_match':raise ValueError('nonexact or unbound source')
    return r

def execute_verified(ir,binding):
    fid=ir.formula_id;sl={s.role:s for s in ir.slots};states=proof(ir)
    if fid!='frame_plus_propagation':
        r=_run(fid,_typed(fid,sl),states,ir.entity,binding)
        return r['exact_fraction'],('bit_rate' if fid in ('nyquist','shannon') else 'time'),[{'target':fid,'value':r['exact_fraction'],'source':r['evidence']}],states
    # Only a full parsed additive graph or existing grammar with every explicit graph condition.
    names={c.condition for c in ir.conditions if c.state=='PASS'}
    serial=any(c.condition=='applicability' and re.fullmatch(SERIAL.replace('?P<condition>','?:'),c.text or '') for c in ir.conditions)
    if not serial and not {'same_path','sequential_delays','constant_rate','all_delays_explicit','serialization_only','one_way'}<=names:raise ValueError('graph scope')
    if set(sl)!={'payload','overhead','rate','length','speed','other_delay'}:raise ValueError('graph slots')
    if F(sl['other_delay'].value)<0:raise ValueError('negative other delay')
    traces=[];combined={}
    for sub,roles in [('frame_time',('payload','overhead','rate')),('prop_delay',('length','speed'))]:
        st={k:State.PASS for k in records('formulas')[sub]['constraint_ids']};combined.update(st)
        r=_run(sub,_typed(sub,{k:sl[k] for k in roles}),st,ir.entity,binding)
        traces.append({'target':sub,'value':r['exact_fraction'],'source':r['evidence']})
    args={'frame_time':[F(traces[0]['value']),'s'],'propagation':[F(traces[1]['value']),'s'],'other_delay':[F(sl['other_delay'].value),'s']}
    st={k:State.PASS for k in records('formulas')['total_delay']['constraint_ids']};combined.update(st)
    r=_run('total_delay',args,st,ir.entity,binding);traces.append({'target':'total_delay','value':r['exact_fraction'],'source':r['evidence']})
    return r['exact_fraction'],'time',traces,combined

def candidate(q,binding=None,*,budget_ms=80):
    start=time.monotonic()
    try:
        if not binding or q.get('description') or q.get('question_type')!='single_choice' or len(q['question'])>1500:return {'status':'unsupported'}
        from canonical_v2253 import safe_matching_view
        q=safe_matching_view(q)
        if q is None:return {'status':'unsupported'}
        from .recognition import compile_natural,compile_prose,compile_graph,SPECS
        from .semantic import EXTRA_TARGETS
        from .scopes import compile_scoped
        stem=q['question'];new_plan=False;ir=extended(stem) or compile_semantic(stem) or compile_natural(stem) or compile_prose(stem) or compile_scoped(stem)
        if ir is None:
            g=compile_graph(stem);ir=g[0] if g else None
        if ir is None and os.getenv('AI4I_V226_PLAN_FAST','off')=='guard':
            ir=note_plan(stem);new_plan=ir is not None
        if new_plan and any(x.semantic=='information' and (F(x.value).denominator!=1 or F(x.value)<0 or (re.search(r'(?:bytes?|octets?)$',x.text,re.I) and (F(x.value)/8).denominator!=1)) for x in ir.slots):return {'status':'unsupported','reason':'nonintegral field size'}
        if ir is None or ir.formula_id not in FAMILIES or ir.route not in ('natural','graph'):return {'status':'unsupported','reason':'no guarded route'}
        val,sem,trace,states=execute_verified(ir,binding)
        prefixes=(*SPECS.get(ir.formula_id,('','',(),()))[2],*EXTRA_TARGETS.get(ir.formula_id,()))
        m=match(val,sem,q['options'],prefixes=prefixes)
        if m['status']!='candidate':return {'status':'unsupported','reason':'option mismatch'}
        if (time.monotonic()-start)*1000>budget_ms:return {'status':'unsupported','reason':'budget'}
        return {'status':'solved','answer':m['answer'],'rule':('v226_plan_fast_' if new_plan else 'v226_guard_')+ir.formula_id,'value':val,'derivation':trace,'contract_states':{k:v.value for k,v in states.items()},'latency_ms':(time.monotonic()-start)*1000}
    except Exception as e:return {'status':'unsupported','reason':type(e).__name__+': '+str(e)[:120]}

def native_candidate(q):
    if os.environ.get('AI4I_V226_MODE')!='guard':return {'status':'unsupported'}
    return candidate(q,_binding)
