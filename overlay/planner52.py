"""Source-bound, conservative natural calculation compiler. No fixture IDs, answer keys,
nearest-choice or arbitrary expressions. Grammar and proof execution are separate.
New branch is shadow by default. Source-bound candidates are not independent validation.
"""
import re,time,hashlib
from fractions import Fraction as F
from dataclasses import dataclass
from functools import lru_cache
from canonical_v2253 import matching_text
from sample_parser import split_sample
from fullbook.compiler.units import NUM,Q,parse
from fullbook.compiler.contract import records,review_gates,verify,evaluate,inverse
from fullbook.compiler.constraints import State
from fullbook.bridge import blocks
from fullbook.compiler.matching import verify_options

# Case insensitive language fragments, case-sensitive physical units.
def L(s):return '(?i:'+s+')'
def G(name,s):return '(?P<'+name+'>'+s+')'
def P(s):return re.compile(s)
N=NUM; B=r'[01]{1,256}'; I=r'[0-9]{1,6}'; W=r'\s*'; END=r'\s*[.;]\s*'; SEP=r'\s*(?:[,;]\s*|\s+và\s+)'; ASK=L(r'(?:hãy\s+)?(?:tính|xác định|tìm)\s+'); TAIL=L(r'\s*(?:là bao nhiêu|bằng bao nhiêu)?\s*\?')
BITS=G('bits',Q); RATE=G('rate',Q); LENGTH=G('length',Q); SPEED=G('speed',Q); DURATION=G('duration',Q)
VIS=re.compile(r'(?i)\b(?:hình|ảnh|sơ đồ|biểu đồ|đồ thị|bảng|figure|table|image)\b')
class Reject(ValueError):pass

@dataclass(frozen=True)
class Value:
    value:object
    semantic:str

class Executor:
    def __init__(self,binding,deadline):self.binding=binding;self.deadline=deadline;self.steps=[];self.source_ids=set()
    def check(self):
        if time.perf_counter()>=self.deadline:raise Reject('budget')
        if len(self.steps)>=12:raise Reject('node_budget')
    def source(self,fid):
        self.check();r=records('formulas')[fid]
        ids=set(r['source']['block_ids']);matched=set(self.binding.get('matched_blocks',()))-set(self.binding.get('mismatched_blocks',()))
        if not ids or not ids<=matched or not ids<=blocks().keys() or fid in review_gates():raise Reject('source_or_review')
        self.source_ids|=ids
        return r
    def call(self,fid,args,conditions):
        r=self.source(fid)
        # Conditions are supplied by trusted grammar handlers, never free text or an LLM.
        if set(conditions)!=set(r['constraint_ids']):raise Reject('condition_set')
        z=evaluate(fid,args,{k:State.PASS for k in conditions},'same_explicit_scope')
        val=z['exact_fraction'] if z['exact_fraction'] is not None else z['value']
        self.steps.append({'formula':fid,'args':args,'conditions':list(conditions),'value':val,'source':r['source'],'ast_crosschecked':z.get('ast_crosschecked',False)})
        return val
    def derived(self,fid,operation,args,value,conditions):
        r=self.source(fid)
        if set(conditions)!=set(r['constraint_ids']):raise Reject('condition_set')
        self.steps.append({'formula':fid,'operation':operation,'args':args,'conditions':list(conditions),'value':value,'source':r['source']})
        return value

def quantity(m,k,sem):
    v=parse(m[k],sem)[0]
    if v<0 or abs(v)>10**15:raise Reject('quantity_domain')
    return v

def positive(v):
    if v<=0:raise Reject('positive_required')
    return v

def integral(v,limit=1000000):
    v=F(v)
    if v.denominator!=1 or not 0<=v<=limit:raise Reject('integer_domain')
    return int(v)

def reduced_csma(m,e):
    n=positive(quantity(m,'bits','information'));integral(n)
    l=positive(quantity(m,'length','distance'))
    # Only the explicitly requested printed reduced inequality (not the exact k=0.66/0.67 model).
    fid='csma_cd_max_length_bound'; r=e.source(fid)
    v=n*100000000/l
    # Re-execute registered forward bound at the equality threshold, not a claim that equality is allowed.
    got=F(e.call(fid,{'frame':[n,'bit'],'rate':[v,'bit/s'],'speed':[F(200000000),'m/s']},('csma_cd_max_length_bound:shared_collision_domain','csma_cd_max_length_bound:repeaters_accounted','csma_cd_max_length_bound:exclusive_bound')))
    if got!=l:raise Reject('forward_check')
    e.derived(fid,'solve_exclusive_rate_bound_from_printed_lv_lt_1e8n',{'frame_bits':n,'length_m':l},v,tuple(r['constraint_ids']))
    return Value(v,'bit_rate')

def bit_period(m,e):
    v=positive(quantity(m,'rate','bit_rate')); z=e.call('bit_time',{'rate':[v,'bit/s']},('bit_time:line_rate',))
    return Value(F(z),'time')

def duration_bits(m,e):
    t=positive(quantity(m,'duration','time')); v=positive(quantity(m,'rate','bit_rate')); n=integral(t*v)
    z=e.call('frame_time',{'payload':[F(n),'bit'],'overhead':[F(0),'bit'],'rate':[v,'bit/s']},('frame_time:complete_frame','frame_time:line_rate','frame_time:gaps_excluded'))
    if F(z)!=t:raise Reject('forward_check')
    return Value(F(n),'information')

def serialization(m,e):
    n=positive(quantity(m,'bits','information'));integral(n);v=positive(quantity(m,'rate','bit_rate'))
    return Value(F(e.call('frame_time',{'payload':[n,'bit'],'overhead':[F(0),'bit'],'rate':[v,'bit/s']},('frame_time:complete_frame','frame_time:line_rate','frame_time:gaps_excluded'))),'time')

def prop(m,e):
    l=positive(quantity(m,'length','distance'));u=positive(quantity(m,'speed','speed'))
    if u>300000000:raise Reject('speed')
    v=F(e.call('prop_delay',{'length':[l,'m'],'speed':[u,'m/s']},('prop_delay:one_way','prop_delay:signal_speed')))
    if m.groupdict().get('roundtrip'):v*=2
    return Value(v,'time')

def encoding(m,e):
    n=integral(F(m['count']));b=integral(F(m['width']));positive(n);positive(b)
    # Source gives fixed-width character encoding and v=f*n. Use explicit width, not inferred encoding.
    v=n*b;e.derived('minimum_bits_for_symbols','fixed_width_concatenation',{'count':n,'bits_per_item':b},v,('minimum_bits_for_symbols:fixed_width_code',))
    return Value(F(v),'information')

def minbits(m,e):
    n=integral(F(m['count']));positive(n)
    z=e.call('minimum_bits_for_symbols',{'symbols':n},('minimum_bits_for_symbols:fixed_width_code',))
    return Value(F(z),'information')

def width_ratio(m,e):
    a,b=integral(F(m['a']),64),integral(F(m['b']),64)
    vals=[F(e.call('address_space',{'bits':n},('address_space:free_bits_not_nodes',))) for n in (a,b)]
    return Value(vals[0]/vals[1],'ratio')

def crc_width(m,e):
    n=integral(F(m['degree']),256);positive(n)
    # The CRC algorithm appends degree(G) zeros and returns degree(G) bits.
    z=e.call('crc_gf2',{'data':'1','generator':'1'+'0'*(n-1)+'1'},('crc_gf2:generic_crc_division',))
    if len(z)!=n:raise Reject('crc_width')
    return Value(F(n),'information')

# Every grammar fully consumes stem. Multiple matches must agree on typed output and proof.
PATS=[
 ('csma_printed_bound',P(L(r'(?:một\s+)?(?:bức điện|khung|bản tin)\s+CSMA/CD\s+(?:có chiều dài|dài)\s*')+BITS+L(r'\s+trên\s+(?:đường dây|dây|tuyến cáp|đoạn cáp|cáp)\s*(?:dài\s*)?')+LENGTH+END+L(r'(?:theo|dùng|áp dụng)\s+(?:bất đẳng thức|công thức|điều kiện)\s+rút gọn\s+(?:trong sách|của giáo trình|trong giáo trình)\s*[,;]?\s*(?:tốc độ (?:truyền|bit))\s+(?:phải\s+)?(?:nhỏ hơn|thấp hơn)\s+(?:ngưỡng|giá trị)\s+nào\s*\?')),reduced_csma),
 ('period',P(L(r'(?:(?:một\s+)?(?:đường truyền|bus|liên kết)\s+(?:có\s+)?)?tốc độ\s+(?:truyền\s+)?bit\s*(?:=|là)?\s*')+RATE+END+ASK+L(r'(?:chu kỳ|thời gian)\s+(?:của\s+một\s+)?bit')+TAIL),bit_period),
 ('bits_in_time',P(L(r'(?:một\s+)?(?:gói|khung|bức điện|bản tin)(?:\s+(?:MBP|CAN|PROFIBUS|Modbus))?\s+(?:kéo dài|được truyền trong)\s*')+DURATION+L(r'\s+(?:ở|với)\s+tốc độ(?:\s+(?:chuẩn|bit|truyền))?\s*')+RATE+END+L(r'(?:xấp xỉ\s+)?bao nhiêu bit (?:được truyền|truyền đi)(?: trong khoảng thời gian đó)?\s*\?')),duration_bits),
 ('serialization',P(L(r'(?:một\s+)?(?:khung|bức điện|bản tin)\s+(?:dài|có tổng cộng)\s*')+BITS+L(r'\s+(?:truyền|được phát)\s+(?:ở|với)\s+tốc độ(?:\s+bit)?\s*')+RATE+END+L(r'(?:chỉ tính thời gian phát|không tính khoảng nghỉ|không có khoảng nghỉ)')+END+ASK+L(r'thời gian (?:phát|gửi)(?: hết| toàn bộ)? (?:khung|bức điện|bản tin)')+TAIL),serialization),
 ('propagation',P(L(r'(?:giả sử\s+)?(?:khoảng cách(?: cực đại)? giữa hai trạm|chiều dài (?:cáp|tuyến))\s*(?:là|=)?\s*')+LENGTH+SEP+L(r'(?:vận tốc|tốc độ) (?:lan truyền|tín hiệu)(?: tín hiệu)?\s*(?:là|=)?\s*')+SPEED+END+L(r'(?:hãy\s+tính\s+)?thời gian\s+')+G('roundtrip',L(r'khứ hồi\s+'))+'?'+L(r'lan truyền(?: một chiều)?')+TAIL),prop),
 ('fixed_width',P(L(r'(?:một\s+)?(?:chuỗi|bản tin|telegram(?: lớp 2)?)\s*(?:gồm\s+)?')+G('count',I)+L(r'\s+(?:ký tự|byte)')+L(r'\s*[,.;]\s*(?:nếu\s+)?mỗi (?:ký tự|byte)\s+(?:dùng|có|được chuyển thành một ký tự UART)\s*')+G('width',I)+L(r'\s+bit(?:\s+như mô tả cho PROFIBUS-FMS/DP)?')+L(r'\s*[,.;]\s*(?:có bao nhiêu bit|tổng số bit(?: đường truyền)? là bao nhiêu)\s*\?')),encoding),
 ('minimum_width',P(L(r'(?:để\s+)?biểu diễn\s*')+G('count',I)+L(r'\s+(?:trạng thái|ký hiệu)(?:\s+phân biệt)?\s+bằng mã nhị phân cố định\s*,?\s*cần tối thiểu bao nhiêu bit\s*\?')),minbits),
 ('address_ratio',P(L(r'(?:nếu\s+)?chỉ tính (?:mọi|tất cả) chuỗi bit có thể có\s*,\s*trường (?:identifier|mã căn cước|địa chỉ)\s*')+G('a',I)+L(r'\s+bit\s+có số tổ hợp gấp bao nhiêu lần trường (?:identifier|mã căn cước|địa chỉ)\s*')+G('b',I)+L(r'\s+bit\s*\?')),width_ratio),
 ('crc_width',P(L(r'đa thức (?:sinh|phát)\s+có bậc\s*')+G('degree',I)+L(r'\s+thì phần dư CRC(?: tối đa)? có bao nhiêu bit\s*\?')),crc_width),
]
# Composable bit sequence program. Explicit scope and all clauses must be consumed.
# Data, transformations and final target are parsed independently; no assumption of order.
INIT=P(L(r'(?:cho\s+)?(?:chuỗi (?:bit |thông tin |dữ liệu )?nguồn|dữ liệu nguồn)\s*(?:là|=|:)\s*')+G('data',B))
STAGES=[
 ('parity',P(L(r'(?:thêm|gắn|bổ sung)\s+(?:1\s+)?(?:bit\s+)?parity\s+')+G('parity',L(r'chẵn|lẻ'))+L(r'\s+vào cuối(?: chuỗi)?'))),
 ('stuff',P(L(r'(?:nhồi bit|chèn bit 0)\s*(?:bằng cách chèn (?:1 )?bit 0\s+)?(?:sau mỗi|sau)\s*')+G('threshold',I)+L(r'\s+bit 1 liên tiếp'))),
 ('crc',P(L(r'(?:tính|gắn|thêm)\s+CRC\s+với đa thức (?:sinh|phát)\s*(?:G\s*=\s*)?')+G('generator',B))),
 ('frame',P(L(r'(?:gắn|thêm)\s+(?:1\s+)?(?:start bit|bit start)\s*\(0\)\s+ở đầu\s+và\s+(?:1\s+)?(?:stop bit|bit stop)\s*\(1\)\s+ở cuối'))),
]
TARGETS={ 'tính chuỗi bit cuối cùng?':'bitstring','chuỗi bit cuối cùng là gì?':'bitstring','tính tổng số bit?':'information','tổng số bit là bao nhiêu?':'information','tính phần dư crc?':'crc','phần dư crc là gì?':'crc' }

def sequence(stem,e):
    parts=re.split(r'\s*;\s*|\.\s+',stem)
    if not 3<=len(parts)<=7:return None
    m=INIT.fullmatch(parts[0]);target=TARGETS.get(parts[-1].casefold())
    if not m or target is None:return None
    data=m['data'];last_crc=None;seen=set()
    for text in parts[1:-1]:
        matches=[(k,p.fullmatch(text)) for k,p in STAGES];matches=[(k,m) for k,m in matches if m]
        if len(matches)!=1:raise Reject('unknown_stage')
        k,m=matches[0]
        if k in seen or 'crc' in seen:raise Reject('stage_order_or_duplicate')
        seen.add(k)
        if k=='parity':
            f='parity_even' if m['parity'].casefold()=='chẵn' else 'parity_odd'
            v=e.call(f,{'data':data},(f+(':even_parity' if f=='parity_even' else ':odd_parity'),));data+=str(v)
        elif k=='stuff':
            n=integral(F(m['threshold']),32);positive(n)
            data=e.call('stuff_ones',{'data':data,'threshold':n},('stuff_ones:generic_ones_stuffing','stuff_ones:payload_region'))
        elif k=='crc':
            g=m['generator'];last_crc=e.call('crc_gf2',{'data':data,'generator':g},('crc_gf2:generic_crc_division',));data+=last_crc
        elif k=='frame':
            # UART source establishes start/stop. No protocol-specific timing inferred.
            if not 5<=len(data)<=9:raise Reject('uart_width')
            size=e.call('uart_length',{'start':1,'data':len(data),'parity':0,'stop':1},('uart_length:uart_settings_explicit',));data='0'+data+'1'
            if int(size)!=len(data):raise Reject('frame_size')
        if len(data)>1024:raise Reject('sequence_size')
    if not seen:return None
    if target=='crc':return Value(last_crc,'bitstring') if last_crc is not None else None
    return Value(data,'bitstring') if target=='bitstring' else Value(F(len(data)),'information')

# A reusable per-option compiler for explicit numeric/sequence claims. It rejects
# unknown claims, duplicated values and unrequested comparison/rounding.
def parse_option(text,semantic):
    s=matching_text(text).strip().rstrip('.')
    if semantic=='bitstring':
        if not re.fullmatch(B,s):raise Reject('bitstring_option')
        return s
    if semantic=='information' and re.fullmatch(NUM,s):return F(integral(parse(s,'count')[0]))
    if semantic=='ratio':
        s=re.sub(r'(?i)\s*lần$','',s)
        # Exact integer powers of two only, optional consistent decimal annotation.
        m=re.fullmatch(r'2\^([0-9]{1,2})(?:\s*\(([0-9.]+)(?:\s+lần)?\))?',s)
        if m:
            v=F(2)**int(m[1]);
            if m[2] and F(int(m[2].replace('.','')))!=v:raise Reject('annotation_disagrees')
            return v
        m=re.fullmatch(r'2([⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2})\s*(?:\(([0-9.]+)(?:\s+lần)?\))?',s)
        if m:
            v=F(2)**int(m[1].translate(str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹','0123456789')))
            if m[2] and F(int(m[2].replace('.','')))!=v:raise Reject('annotation_disagrees')
            return v
    if semantic=='ratio' and re.fullmatch(r'[0-9]{1,8}/[0-9]{1,8}',s):return F(s)
    return parse(s,semantic)[0]

def option_proof(v,opts,kind):
    # Multi-answer numerical claims require explicit equality for each independent claim;
    # unknown/negative/composite prose is not interpreted as false.
    states={};parsed=[]
    for k,s in opts.items():
        try:
            if kind=='multi_answer':
                m=re.fullmatch(r'(?i)(?:kết quả|giá trị|tổng số bit)\s*(?:=|là|bằng)\s*(.+)',s)
                if not m:raise Reject('unsupported_claim')
                s=m[1]
            a=parse_option(s,v.semantic);parsed.append(a);states[k]=State.PASS if a==v.value else State.FAIL
        except (ValueError,TypeError,KeyError,ArithmeticError):states[k]=State.UNKNOWN
    if kind=='single_choice' and len(set(parsed))!=len(parsed):return None,states
    label=verify_options(states,kind)
    return (''.join(label) if isinstance(label,list) else label),states

def probe(view,binding,budget_ms=100):
    t=time.perf_counter();out={'candidate':None,'automatic_answer_allowed':False,'reason':'unsupported','steps':[],'model_calls':0,'raw_sha256':hashlib.sha256(view.encode()).hexdigest()}
    try:
        if len(view)>3000:raise Reject('length')
        item=split_sample(view)
        if not item:raise Reject('layout')
        (_,kind),raw_stem,opts=item
        if kind not in ('single_choice','multi_answer','true_false') or len(opts)!=(2 if kind=='true_false' else 4) or any('\n' in x or VIS.search(x) for x in [raw_stem,*opts.values()]):raise Reject('shape_or_visual')
        if len(set(matching_text(v).casefold() for v in opts.values()))!=len(opts):raise Reject('duplicate')
        stem=matching_text(raw_stem);deadline=t+min(100,max(1,budget_ms))/1000;e=Executor(binding,deadline)
        from bitplan52 import named_crc_tf,stuff_options
        specialized=None
        if kind=='true_false' and {k:v.casefold() for k,v in opts.items()}=={'A':'đúng','B':'sai'}:specialized=named_crc_tf(stem,e)
        elif kind=='multi_answer':specialized=stuff_options(stem,opts,e)
        if specialized is not None:
            label,checks,detail,name=specialized
            out.update(grammar=name,steps=e.steps,details=detail,source_ids=sorted(e.source_ids),checks={k:s.value for k,s in checks.items()})
            if not label or State.UNKNOWN in checks.values():raise Reject('option_unknown_or_ambiguous')
            if time.perf_counter()>=deadline:raise Reject('budget')
            out.update(candidate=label,reason='eligible')
            return _finish(out,t)
        if kind!='single_choice':raise Reject('unsupported_claim_grammar')
        hits=[(name,m,fn) for name,p,fn in PATS if (m:=p.fullmatch(stem))]
        if len(hits)>1:raise Reject('grammar_conflict')
        if hits:
            name,m,fn=hits[0];value=fn(m,e);out['slots']={k:{'text':v,'span':m.span(k)} for k,v in m.groupdict().items() if v is not None}
        else:
            name='bit_sequence_dag';value=sequence(stem,e)
        if value is None:raise Reject('unsupported_grammar')
        label,checks=option_proof(value,opts,kind)
        out.update(grammar=name,steps=e.steps,value=str(value.value),semantic=value.semantic,source_ids=sorted(e.source_ids),checks={k:s.value for k,s in checks.items()})
        if not label:raise Reject('option_unknown_or_ambiguous')
        if time.perf_counter()>=deadline:raise Reject('budget')
        out.update(candidate=label,reason='eligible')
    except Reject as ex:out['reason']=str(ex)
    except (ValueError,TypeError,KeyError,ArithmeticError) as ex:out['reason']='execution_reject:'+type(ex).__name__+':'+str(ex)[:100]
    return _finish(out,t)

def _finish(out,t):
    import json
    out['latency_ms']=(time.perf_counter()-t)*1000
    return json.loads(json.dumps(out,ensure_ascii=False,default=str))

def warmup():
    verify();blocks();records('formulas')
    from fullbook.compiler.units import pint_registry
    pint_registry()
    import sympy
