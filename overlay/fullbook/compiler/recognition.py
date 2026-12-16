"""Conservative natural-language compiler. Full consumption, explicit target, source spans.
Retrieval ranks candidates; fuzzy scores never license execution. No options in extraction.
"""
import re,unicodedata
from functools import lru_cache
from .ir import Slot,Evidence,ReasoningIR
from .units import Q,NUM,parse
from ..bridge import load

# Each role is a semantic type plus aliases. Names alone never prove scope.
ROLES={
 'payload':('information',('dữ liệu','dữ liệu hữu ích','payload')),
 'overhead':('information',('phụ trợ','phần phụ trợ','overhead')),
 'rate':('bit_rate',('tốc độ truyền bit','tốc độ bit','tốc độ đường truyền','tốc độ truyền','bit rate')),
 'time':('time',('thời gian phát khung','thời gian bit','chu kỳ bit','thời gian lan truyền','thời gian trung bình giữa hai lần lỗi')),
 'length':('distance',('chiều dài tuyến','chiều dài cáp','khoảng cách','chiều dài')),
 'speed':('speed',('vận tốc lan truyền tín hiệu','tốc độ lan truyền tín hiệu','vận tốc lan truyền','tốc độ lan truyền')),
 'baud':('symbol_rate',('tốc độ nhịp','tần số nhịp','tốc độ ký hiệu','baud rate')),
 'bits_per_symbol':('count',('số bit mỗi nhịp','số bit mỗi ký hiệu','bit mỗi nhịp')),
 'bandwidth':('bandwidth',('độ rộng băng thông','băng thông')),
 'levels':('count',('số mức tín hiệu','số mức trạng thái','số mức')),
 'snr_linear':('ratio',('tỉ lệ tín hiệu nhiễu tuyến tính','tỷ lệ tín hiệu nhiễu tuyến tính','s/n tuyến tính','s/n')),
 'snr_db':('snr_db',('s/n','snr')),
 'epsilon':('ratio',('hằng số điện môi tương đối','hệ số điện môi tương đối','ε')),
 'errors':('count',('số bit lỗi','số bit bị lỗi')),
 'total_bits':('count',('tổng số bit','số bit truyền')),
 'undetected_frames':('count',('số khung lỗi không phát hiện','số khung lỗi không được phát hiện')),
 'total_frames':('count',('tổng số khung','số khung truyền')),
 'frame':('information',('chiều dài khung','kích thước khung','độ dài khung')),
 'residual':('ratio',('tỉ lệ lỗi còn lại','tỷ lệ lỗi còn lại')),
 'ratio':('ratio',('tỉ lệ bit lỗi','tỷ lệ bit lỗi','ber','tỉ lệ lỗi còn lại','tỷ lệ lỗi còn lại','hiệu suất sử dụng bus')),
 'useful_time':('time',('thời gian hữu ích','thời gian truyền hữu ích')),
 'total_time':('time',('tổng thời gian','thời gian toàn bộ')),
 'voltage':('voltage',('điện áp','hiệu điện thế')),
 'resistance':('resistance',('điện trở','trở kháng điện trở')),
 'current':('current',('dòng điện','cường độ dòng điện')),
 'frame_time':('time',('thời gian phát khung','thời gian phát')),
 'propagation':('time',('thời gian lan truyền','trễ lan truyền')),
 'other_delay':('time',('tổng trễ khác','trễ khác','thời gian khác')),
}
# target, allowed inputs, full target aliases, required scope markers. Each scope is explicit.
SPECS={
 'frame_time':('time',('payload','overhead','rate'),('thời gian phát khung','thời gian phát cả khung','thời gian đưa toàn bộ bit lên đường truyền','thời gian đưa toàn bộ bit lên bus','thời gian phát toàn bộ khung','thời gian gửi hết khung'),('không có khoảng nghỉ','không có khoảng lặng','chỉ tính thời gian phát','không tính khoảng nghỉ')),
 'bit_time':('time',('rate',),('chu kỳ bit','chu kỳ của một bit','thời gian bit','thời gian của một bit'),()),
 'prop_delay':('time',('length','speed'),('thời gian lan truyền','thời gian lan truyền tín hiệu','trễ lan truyền một chiều'),('một chiều','lan truyền một chiều')),
 'bit_rate':('rate',('baud','bits_per_symbol'),('tốc độ bit','tốc độ truyền bit'),('mã hóa cố định','số bit mỗi nhịp cố định','mỗi nhịp như nhau')),
 'nyquist':('rate',('bandwidth','levels'),('tốc độ bit tối đa','tốc độ truyền bit tối đa','dung lượng kênh'),('kênh lý tưởng không nhiễu','kênh không nhiễu','kênh lý tưởng không có nhiễu')),
 'shannon':('rate',('bandwidth','snr_linear'),('dung lượng kênh','tốc độ bit tối đa','tốc độ truyền bit tối đa'),('kênh có nhiễu','kênh nhiễu')),
 'prop_dielectric':('time',('length','epsilon'),('thời gian lan truyền','thời gian lan truyền tín hiệu'),('mô hình điện môi tương đối','môi trường điện môi đồng nhất')),
 'ber':('ratio',('errors','total_bits'),('ber','tỉ lệ bit lỗi','tỷ lệ bit lỗi'),()),
 'residual_error':('ratio',('undetected_frames','total_frames'),('tỉ lệ lỗi còn lại','tỷ lệ lỗi còn lại'),()),
 'mtbf':('time',('frame','rate','residual'),('mtbf','thời gian trung bình giữa hai lần lỗi'),('truyền liên tục',)),
 'bus_utilization':('ratio',('useful_time','total_time'),('hiệu suất sử dụng bus','tỉ lệ thời gian hữu ích'),()),
 'termination_current':('current',('voltage','resistance'),('dòng điện','cường độ dòng điện'),('điện trở thuần',)),
 'total_delay':('time',('frame_time','propagation','other_delay'),('tổng thời gian','tổng trễ','tổng độ trễ'),('các trễ nối tiếp cùng tuyến','các trễ tuần tự cùng tuyến')),
}
# Retrieval also indexes all handoff metadata for advisory top-k, never automatic by similarity.
@lru_cache(maxsize=1)
def index():
    from ..typed_routes import SPECS as legacy
    records={r['id']:r for r in load('formula_registry.json')}
    docs={k:[k.replace('_',' ')] for k in records}
    for scope,(fid,targets,aliases) in legacy.items():docs[fid].extend([scope,*targets])
    for fid,(_,_,targets,markers) in SPECS.items():docs[fid].extend([*targets,*markers])
    from .contract import aliases
    for k,v in aliases().items():docs[k].extend(v)
    return {k:tuple(dict.fromkeys(v)) for k,v in docs.items()}

def retrieve(stem,limit=5):
    from rapidfuzz import fuzz
    s=stem.casefold(); words=set(re.findall(r'\w+',s)); scores=[]
    for fid,aliases in index().items():
        exact=max((len(a.split()) for a in aliases if re.search(r'(?<!\w)'+re.escape(a.casefold())+r'(?!\w)',s)),default=0)
        # Token overlap only for shortlist; fuzzy near-alias is deliberately capped.
        score=max((len(words & set(a.casefold().split()))/max(1,len(set(a.split()))) for a in aliases),default=0)
        if exact or score>=.65:scores.append((exact,score,max(fuzz.token_set_ratio(s,a) for a in aliases),fid))
    return [x[-1] for x in sorted(scores,reverse=True)[:limit]]

def norm(stem):
    # Preserve normalized text exactly for offsets. Never casefold SI unit strings.
    from canonical_v2253 import matching_text
    return matching_text(stem)

def slot(stem,role,semantic,start,end,entity='target_1'):
    value,_=parse(stem[start:end],semantic)
    from .units import base_unit
    return Slot(role=role,value=str(value),unit=base_unit(semantic),semantic=semantic,entity=entity,start=start,end=end,text=stem[start:end])

ASK=re.compile(r'(?:^|[.;]\s*)(?:hãy\s+)?(?:tính|xác định|tìm)\s+(?P<target>[^?;.]+?)\s*(?:là bao nhiêu|bằng bao nhiêu)?\s*\?$',re.I)
# A whole controlled clause with explicit name/value or reverse value/name.
def _clause(stem,start,end,roles):
    text=stem[start:end]; matches=[]
    for role in roles:
        sem,aliases=ROLES[role]; alias='(?:'+'|'.join(re.escape(x) for x in sorted(aliases,key=len,reverse=True))+')'
        value=NUM if sem in ('count','ratio') else Q
        if sem=='ratio':value=NUM+r'(?:\s*%)?'
        # Scoped case-insensitivity for labels only, not unit prefixes.
        for pat in [r'(?i:'+alias+r')\s*(?:=|là|:)?\s*(?P<value>'+value+r')',r'(?P<value>'+value+r')\s+(?i:'+alias+r')']:
            m=re.fullmatch(pat,text)
            if m:
                a,b=m.span('value');matches.append(slot(stem,role,sem,start+a,start+b))
    if len(matches)!=1:raise ValueError('ambiguous or unknown data clause')
    return matches[0]

def compile_natural(stem):
    """Generic named-clause grammar, inverse targets and conditions; no silent skipped clauses."""
    stem=norm(stem)
    if len(stem)>1500:return None
    m=ASK.search(stem)
    if not m:return None
    target=m['target'].strip().casefold();body=stem[:m.start()].strip();hits=[]
    # Explicit scopes separated by semicolon/period; commas only when followed by whitespace,
    # never inside decimal notation. Unknown context is a rejection, not dropped text.
    clauses=[]
    offset=0
    for sep in [*re.finditer(r';|,(?=\s)',body),None]:
        end=sep.start() if sep else len(body)
        raw=body[offset:end];a=offset+len(raw)-len(raw.lstrip());b=offset+len(raw.rstrip())
        if a>=b:return None
        clauses.append((a,b));offset=sep.end() if sep else len(body)
    for fid,(out,inputs,aliases,markers) in SPECS.items():
        if target in aliases:goal=out
        else:
            from .symbolic import SPECS as inv
            if fid not in inv:continue
            invtargets=[k for k in inputs if target in ROLES[k][1]]
            if len(invtargets)!=1:continue
            goal=invtargets[0]
        needed=set(inputs) if goal==out else (set(inputs)-{goal})|{out}
        # output slot name has a narrower alias set; only accept formula-specific out phrase.
        if goal!=out and out not in ROLES:continue
        evidence=[];slots=[];seen=False
        try:
            for a,b in clauses:
                txt=stem[a:b];low=txt.casefold()
                if low in markers:
                    if seen:raise ValueError('duplicate scope')
                    seen=True;evidence.append(Evidence(condition='applicability',state='PASS',start=a,end=b,text=txt));continue
                # Inverse target disambiguation must use formula-specific output alias.
                if goal!=out and out in needed:
                    out_sem=ROLES[out][0];alias='|'.join(re.escape(x) for x in sorted(aliases,key=len,reverse=True));vv=NUM+r'(?:\s*%)?' if out_sem=='ratio' else Q
                    mo=re.fullmatch(r'(?i:(?:'+alias+r'))\s*(?:=|là|:)?\s*(?P<value>'+vv+r')',txt)
                    if mo:
                        x,y=mo.span('value');slots.append(slot(stem,out,out_sem,a+x,a+y));continue
                slots.append(_clause(stem,a,b,needed-{out} if goal!=out else needed))
            if markers and not seen:continue
            if {x.role for x in slots}!=needed or len(slots)!=len(needed):continue
            hits.append(ReasoningIR(stem=stem,formula_id=fid,target=goal,entity='target_1',slots=tuple(slots),conditions=tuple(evidence),route='natural' if goal==out else 'inverse'))
        except (ValueError,KeyError,TypeError):continue
    return hits[0] if len(hits)==1 else None

# Fully consumed natural prose variants, reusable role grammar; no test IDs or values.
# A single object is explicitly introduced. Additional sentences/quantities reject.
def _group(role,pattern):return '(?P<'+role+'>'+pattern+')'
def _lit(pattern):return '(?i:'+pattern+')'
def _rx(*parts):return re.compile(''.join(parts))
RATE=_group('rate',Q); LENGTH=_group('length',Q); SPEED=_group('speed',Q); PAY=_group('payload',Q); OVER=_group('overhead',Q)
FREQ=_group('bandwidth',Q); LEVELS=_group('levels',NUM); SNR=_group('snr_linear',NUM); EPS=_group('epsilon',NUM)
END=_lit(r'\s*[.;]\s*(?:hãy )?(?:tính|xác định)\s+')
TIMEASK=_lit(r'(?:thời gian (?:phát (?:cả |toàn bộ )?khung|đưa toàn bộ bit lên (?:bus|đường truyền)|gửi hết khung))(?: là bao nhiêu)?\?')
CAPASK=_lit(r'(?:tốc độ (?:truyền )?bit tối đa|dung lượng kênh)(?: là bao nhiêu)?\?')
PROSE=[
 ('frame_time',_rx(_lit(r'(?:một )?(?:khung|bức điện|bản tin) (?:gồm|chứa|có) '),PAY,_lit(r' (?:dữ liệu|dữ liệu hữu ích) (?:và|cộng) '),OVER,_lit(r' (?:phần )?(?:phụ trợ|overhead),? (?:được )?(?:phát|gửi|truyền) (?:với|ở) tốc độ(?: bit)? '),RATE,_lit(r',? '),_group('condition',_lit(r'không (?:có|tính) khoảng (?:nghỉ|lặng)')),END,TIMEASK)),
 ('frame_time',_rx(_lit(r'(?:một )?(?:đường truyền|kênh truyền) (?:có tốc độ(?: bit)? )?'),RATE,_lit(r' (?:gửi|phát|truyền) (?:một )?(?:khung|bản tin|bức điện) (?:gồm|chứa|có) '),PAY,_lit(r' (?:dữ liệu|dữ liệu hữu ích) (?:và|cộng) '),OVER,_lit(r' (?:phần )?(?:phụ trợ|overhead),? '),_group('condition',_lit(r'không (?:có|tính) khoảng (?:nghỉ|lặng)')),END,TIMEASK)),
 ('bit_time',_rx(_lit(r'(?:một )?(?:đường truyền|kênh truyền) (?:có|hoạt động với) tốc độ(?: truyền)? bit (?:là )?'),RATE,END,_lit(r'(?:chu kỳ (?:của một )?bit|thời gian (?:của một )?bit)(?: là bao nhiêu)?\?'))),
 ('nyquist',_rx(_lit(r'(?:một )?'),_group('condition',_lit(r'kênh (?:truyền dẫn )?(?:lý tưởng )?không (?:có )?nhiễu')),_lit(r' có (?:độ rộng )?băng thông (?:H\s*=\s*)?'),FREQ,_lit(r' (?:và )?(?:sử dụng|có) '),LEVELS,_lit(r' mức (?:tín hiệu|trạng thái)(?:\s*\(X\s*=\s*(?P<duplicate_level>\d+)\))?'),END,CAPASK)),
 ('shannon',_rx(_lit(r'(?:một )?'),_group('condition',_lit(r'kênh (?:truyền dẫn )?có nhiễu')),_lit(r' có (?:độ rộng )?băng thông (?:H\s*=\s*)?'),FREQ,_lit(r',? (?:và )?(?:tỉ lệ|tỷ lệ) tín hiệu[-– ]nhiễu(?: tuyến tính)? (?:S/N\s*=\s*)?'),SNR,END,CAPASK)),
 ('prop_delay',_rx(_lit(r'(?:một )?(?:tuyến cáp|đường truyền|liên kết) (?:dài|có chiều dài) '),LENGTH,_lit(r',? (?:vận tốc|tốc độ) lan truyền(?: tín hiệu)? (?:là )?'),SPEED,END,_lit(r'thời gian lan truyền '),_group('condition',_lit(r'một chiều')),_lit(r'(?: là bao nhiêu)?\?'))),
]

def compile_prose(stem):
    stem=norm(stem)
    if len(stem)>1500:return None
    hits=[]
    for fid,p in PROSE:
        m=p.fullmatch(stem)
        if not m:continue
        try:
            out,roles,_,_=SPECS[fid];slots=tuple(slot(stem,k,ROLES[k][0],*m.span(k)) for k in roles)
            d=m.groupdict()
            if d.get('duplicate_level') and int(d['duplicate_level'])!=int(next(s.value for s in slots if s.role=='levels')):continue
            evidence=(Evidence(condition='applicability',state='PASS',start=m.start('condition'),end=m.end('condition'),text=d['condition']),) if d.get('condition') else ()
            hits.append(ReasoningIR(stem=stem,formula_id=fid,target=out,entity='target_1',slots=slots,conditions=evidence))
        except (ValueError,TypeError,KeyError):continue
    return hits[0] if len(hits)==1 else None

def compile_graph(stem):
    """Explicit one-path serial transmission + propagation + other delays.
    Every clause bound; no default zero or invented graph. Supports either order of slots.
    """
    from .graph import Node,Value
    from .constraints import State
    stem=norm(stem);m=ASK.search(stem)
    if not m or m['target'].casefold() not in ('tổng thời gian đầu cuối','tổng độ trễ đầu cuối','thời gian từ phát bit đầu đến nhận bit cuối'):return None
    roles=('payload','overhead','rate','length','speed','other_delay');slots=[];conditions=[]
    markers={'một tuyến duy nhất':'same_path','các trễ nối tiếp':'sequential_delays','đã tính đủ các trễ khác':'all_delays_explicit','chỉ tính thời gian phát trong khung':'serialization_only','tốc độ bit không đổi':'constant_rate','lan truyền một chiều':'one_way'}
    body=stem[:m.start()];pos=0
    try:
        for part in body.split(';'):
            a=pos+len(part)-len(part.lstrip());b=pos+len(part.rstrip());pos+=len(part)+1
            txt=stem[a:b];k=markers.get(txt.casefold())
            if k:conditions.append(Evidence(condition=k,state='PASS',start=a,end=b,text=txt))
            else:slots.append(_clause(stem,a,b,roles))
        if {s.role for s in slots}!=set(roles) or len(slots)!=len(roles) or {x.condition for x in conditions}!=set(markers.values()) or len(conditions)!=len(markers):return None
        ir=ReasoningIR(stem=stem,formula_id='frame_plus_propagation',target='time',entity='target_1',slots=tuple(slots),conditions=tuple(conditions),route='graph')
        nodes=[Node(id='tx',formula_id='frame_time',inputs={k:k for k in ('payload','overhead','rate')},output_semantic='time',entity=ir.entity),Node(id='prop',formula_id='prop_delay',inputs={k:k for k in ('length','speed')},output_semantic='time',entity=ir.entity),Node(id='total',formula_id='total_delay',inputs={'frame_time':'tx','propagation':'prop','other_delay':'other_delay'},output_semantic='time',entity=ir.entity)]
        return ir,nodes,{s.role:Value(value=s.value,semantic=s.semantic,entity=s.entity) for s in slots},{(ir.entity,c.condition):State.PASS for c in conditions}
    except (ValueError,TypeError,KeyError):return None
