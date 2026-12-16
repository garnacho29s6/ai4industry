"""Compositional single-scope recognition. No option/gold input, no fuzzy execution.
A finite phrase lexicon is shared across families; every token must be consumed.
Unbound objects, extra facts, negation and unknown clauses abstain. Advisory only.
"""
import re,unicodedata
from functools import lru_cache
from .recognition import ROLES as BASE_ROLES,SPECS as BASE_SPECS,norm,slot
from .ir import Evidence,ReasoningIR
from .units import NUM,Q
from .symbolic import SPECS as INVERSE
from .protocol_specs import PROTOCOL,ROLES as PROTOCOL_ROLES

ROLES={**BASE_ROLES,**PROTOCOL_ROLES}
SPECS=dict(BASE_SPECS)

# Extra domain aliases, rather than complete question templates.
EXTRA_ROLES={
 'payload':('dữ liệu tải','tải hữu ích','phần dữ liệu','dữ liệu thực'),
 'overhead':('phần điều khiển','dữ liệu phụ trợ','chi phí phụ trợ'),
 'rate':('tốc độ','tốc độ phát bit','tốc độ bit đường truyền','bit rate'),
 'baud':('gửi','phát'),
 'bandwidth':('H','bề rộng băng tần','độ rộng dải tần'),
 'length':('dài','chiều dài liên kết','độ dài tuyến','chiều dài đường dẫn','độ dài cáp'),
 'speed':('vận tốc tín hiệu','vận tốc truyền tín hiệu','vận tốc truyền','vận tốc'),
 'levels':('mức tín hiệu','mức trạng thái','mức mã hóa'),
 'bits_per_symbol':('bit/nhịp','bit/ký hiệu','bit mỗi ký hiệu'),
 'total_bits':('bit đã truyền','bit truyền đi'),
 'errors':('bit lỗi','bit bị lỗi'),
 'total_frames':('khung đã truyền','khung truyền đi'),
 'undetected_frames':('khung lỗi không phát hiện','khung lỗi không được phát hiện'),

 'snr_linear':('tỷ số tín hiệu trên nhiễu tuyến tính','tỉ số tín hiệu trên nhiễu tuyến tính','tỷ số tín hiệu-nhiễu tuyến tính','tỷ lệ tín hiệu-nhiễu tuyến tính','tỉ lệ tín hiệu-nhiễu tuyến tính','tỷ số công suất S/N tuyến tính','tỷ số tín hiệu nhiễu','tỉ số tín hiệu nhiễu','tỷ lệ tín hiệu nhiễu','tỉ lệ tín hiệu nhiễu'),
 'epsilon':('điện môi tương đối','hằng số điện môi','hệ số điện môi'),
 'frame':('khung dài','khung có độ dài'),
 'ratio':('tỷ số bit lỗi','tỉ số bit lỗi'),
}
EXTRA_TARGETS={
 'frame_time':('thời gian đưa hết khung lên bus','thời gian đưa hết khung lên đường truyền','thời gian phát hết khung','thời gian phát toàn bộ bản tin','thời gian phát bản tin','thời gian truyền hết khung lên bus','thời gian truyền hết bản tin lên đường truyền','thời gian tuần tự hóa khung'),
 'prop_delay':('trễ lan truyền','độ trễ lan truyền','trễ lan truyền tín hiệu','thời gian truyền lan'),
 'prop_dielectric':('trễ lan truyền','độ trễ lan truyền','trễ lan truyền tín hiệu'),
 'nyquist':('dung lượng tối đa','tốc độ bit cực đại','tốc độ truyền bit cực đại'),
 'shannon':('dung lượng tối đa','tốc độ bit cực đại','tốc độ truyền bit cực đại','dung lượng cực đại theo Shannon'),
 'bit_rate':('tốc độ bit đường truyền','tốc độ truyền bit đường truyền'),
 'bit_time':('độ dài thời gian của một bit','khoảng thời gian một bit'),
 'ber':('tỷ số bit lỗi','tỉ số bit lỗi'),
 'residual_error':('tỷ lệ khung lỗi không phát hiện','tỉ lệ khung lỗi không phát hiện'),
 'total_delay':('tổng thời gian đầu cuối','tổng độ trễ đầu cuối'),
 'bus_utilization':('hiệu suất bus','tỷ lệ thời gian hữu ích'),
}
MARKERS={
 'frame_time':('phát liên tục','không khoảng nghỉ','bỏ qua khoảng nghỉ','bỏ qua thời gian nghỉ','không tính thời gian nghỉ','không có khoảng trống giữa các bit','chỉ tính thời gian đưa bit lên đường truyền'),
 'prop_delay':('một chiều','chỉ xét một chiều','không tính chiều về'),
 'nyquist':('lý tưởng không nhiễu','lý tưởng không có nhiễu','không nhiễu','không có nhiễu'),
 'shannon':('có nhiễu','nhiễu'),
 'bit_rate':('mã hóa không đổi','số bit trên mỗi ký hiệu không đổi','cố định'),
 'prop_dielectric':('điện môi đồng nhất','môi trường đồng nhất có điện môi tương đối'),
 'mtbf':('phát liên tục','gửi liên tục'),
 'termination_current':('thuần trở',),
}
# Subject must be a single, unambiguous object introduced at start; never swallow another entity.
SUBJECTS={
 'frame_time':r'(?:khung(?: dữ liệu)?|bản tin|bức điện|đường truyền|liên kết|bus)',
 'bit_time':r'(?:đường truyền|liên kết|kênh(?: truyền)?|bus)',
 'prop_delay':r'(?:tuyến(?: cáp)?|đường truyền|liên kết|cáp|tín hiệu lan truyền)',
 'prop_dielectric':r'(?:tuyến(?: cáp)?|đường truyền|liên kết|cáp|môi trường)',
 'nyquist':r'kênh(?: truyền dẫn| truyền)?', 'shannon':r'kênh(?: truyền dẫn| truyền)?',
 'bit_rate':r'(?:kênh(?: truyền)?|bộ mã(?: hóa)?|đường truyền)',
 'ber':r'(?:liên kết|đường truyền|kênh(?: truyền)?|phép đo|thí nghiệm)',
 'residual_error':r'(?:liên kết|đường truyền|kênh(?: truyền)?|phép đo|thí nghiệm)',
 'mtbf':r'(?:liên kết|đường truyền|kênh(?: truyền)?|bus)',
 'bus_utilization':r'(?:bus|đường truyền|liên kết|chu kỳ bus)',
 'termination_current':r'(?:điện trở|mạch|mạch điện)',
 'total_delay':r'(?:liên kết|đường truyền|tuyến(?: cáp)?)',
}
for _fid,(_sem,_roles,_targets,_groups,_sub) in PROTOCOL.items():
 SPECS[_fid]=('result',_roles,_targets,tuple(x for xs in _groups.values() for x in xs))
 SUBJECTS[_fid]=_sub
SPECS['frame_plus_propagation']=('time',('payload','overhead','rate','length','speed','other_delay'),('thời gian từ phát bit đầu đến nhận bit cuối','từ phát bit đầu đến nhận bit cuối mất bao lâu','tổng thời gian đầu cuối','tổng độ trễ đầu cuối'),('một tuyến duy nhất','đi trên cùng tuyến','các trễ nối tiếp','tốc độ bit không đổi','đã tính đủ các trễ khác','thời gian phát chỉ tính đưa bit lên đường truyền','lan truyền một chiều'))
SUBJECTS['frame_plus_propagation']=r'(?:khung(?: dữ liệu)?|bản tin|bức điện)'
EXTRA_ROLES['other_delay']=('trễ khác tổng cộng','tổng các trễ khác')
# Whole input token matching; punctuation consumed separately, numeric decimals never split.
JOIN=re.compile(r'(?i)(?:\s*[,;.]\s*|\s+(?:và|va|cộng|cong|với|voi)\s+|\s+)')
# We only accept a final, distinct query, never infer target from an option or body keyword.
BOUNDARY=re.compile(r'(?<=[.;])\s+|\s*;\s*')
QUERY_START=re.compile(r'(?i)^(?:(?:hãy|hay|chỉ|chi)\s+)?(?:tính|tinh|xác định|xac dinh|tìm|tim|hỏi|hoi)\s+')
QUERY_END=re.compile(r'(?i)\s*(?:là bao nhiêu|la bao nhieu|bằng bao nhiêu|bang bao nhieu|có giá trị bao nhiêu|co gia tri bao nhieu)\s*[?.]?$')

def fold(s):
 return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn').replace('đ','d').replace('Đ','D')

@lru_cache(maxsize=512)
def _alt(xs):
 xs=set(xs);xs.update(fold(x) for x in tuple(xs))
 return '(?i:(?:'+'|'.join(re.escape(x) for x in sorted(xs,key=lambda x:(-len(x),x)))+'))'

@lru_cache(maxsize=128)
def _phrase_rx(p):return re.compile('(?:'+p+'|'+fold(p)+')',re.I)

def _value(sem):
 if sem=='load':return r'(?:[0-9]{1,8}\s*/\s*[0-9]{1,8}\s*UL|'+Q+')'
 return NUM+r'(?:\s*%)?' if sem=='ratio' else NUM if sem=='count' else Q

@lru_cache(maxsize=128)
def _patterns(fid,goal):
 out,inputs,targets,markers=SPECS[fid]
 targets=(*targets,*EXTRA_TARGETS.get(fid,()))
 roles=set(inputs) if goal==out else (set(inputs)-{goal})|{out}
 pats=[]
 for role in sorted(roles):
  sem,aliases=ROLES[role]; aliases=(*aliases,*EXTRA_ROLES.get(role,()))
  if role==out and goal!=out:
   aliases=targets+({'frame_time':('phát liên tục trong','thời gian phát'), 'prop_delay':('trễ','thời gian lan truyền')}.get(fid,()))
  a=_alt(aliases);v='(?P<value>'+_value(sem)+r')(?![\w/])'
  # Optional assignment, never ignore a symbol or qualifier of unknown meaning.
  for p in [a+r'\s*(?:(?:=|:|(?i:là|la|bằng|bang))\s*)?'+v, v+r'\s+'+a]:
   pats.append((role,sem,re.compile(p)))
  if fid=='uart_length' and role in ('start','data','parity','stop'):
   for suffix in {'start':('start','khởi đầu','bắt đầu'),'data':('dữ liệu',),'parity':('parity','chẵn lẻ'),'stop':('stop','dừng')}[role]:
    pats.append((role,sem,re.compile(v+r'\s+'+_alt((suffix,)))))
  if role=='bits_per_symbol':pats.append((role,sem,re.compile(_alt(('mỗi ký hiệu mang','mỗi nhịp mang','mỗi ký hiệu chứa'))+r'\s*'+v+r'\s*'+_alt(('bit',))+r'(?!\w)')))
 allmarkers=(*markers,*MARKERS.get(fid,()))
 cm=re.compile(_alt(allmarkers)+r'(?!\w)') if allmarkers else None
 subject=_phrase_rx(r'(?:(?:một|xét|cho)\s+)?(?:'+SUBJECTS[fid]+r')(?:\s+(?:đích|đang xét))?(?!\w)')
 # These are grammar connectors only at initial position, not arbitrary ignored words.
 introducer=_phrase_rx(r'(?:có|gồm|chứa|sử dụng|dùng|hoạt động với|được phát với|được gửi với)\s+')
 return roles,pats,cm,subject,introducer

def _query(fid,goal,txt,offset):
 out,inputs,targets,markers=SPECS[fid]
 aliases=(*targets,*EXTRA_TARGETS.get(fid,())) if goal==out else (*ROLES[goal][1],*EXTRA_ROLES.get(goal,()))
 prefix=QUERY_START.match(txt); suffix=QUERY_END.search(txt)
 if fid=='bit_rate' and goal=='bits_per_symbol' and re.fullmatch(_alt(('mỗi ký hiệu mang bao nhiêu bit','mỗi nhịp mang bao nhiêu bit','mỗi ký hiệu chứa bao nhiêu bit'))+r'[?.]?',txt):return []
 if fid=='frame_plus_propagation' and re.fullmatch(_alt(('từ phát bit đầu đến nhận bit cuối mất bao lâu',))+r'[?.]?',txt):return []
 if not prefix and not suffix:return None
 a=prefix.end() if prefix else 0;b=suffix.start() if suffix else len(txt.rstrip('?. '))
 # A comma separating a trailing condition from the question particle is syntax.
 if suffix:b=len(txt[:b].rstrip(' ,'))
 if a>=b:return None
 content=txt[a:b].strip(); cstart=offset+a+len(txt[a:b])-len(txt[a:b].lstrip())
 m=re.match(_alt(aliases)+r'(?!\w)',content)
 if not m:return None
 tail=content[m.end():]; evidence=[]
 # An explicitly one-way target is itself a source-bound applicability condition.
 if fid=='prop_delay' and fold(m[0].casefold()).endswith('mot chieu'):
  x=m.end()-len('một chiều');evidence.append(Evidence(condition='applicability',state='PASS',start=cstart+x,end=cstart+m.end(),text=content[x:m.end()]))
 if tail:
  tailstart=m.end();sp=re.match(r'\s*[,]?\s*',tail);tailstart+=sp.end();tail=content[tailstart:]
  # Target suffix is one scoped condition (e.g. one-way). No unparsed qualifiers.
  if fold(tail.casefold()) not in {fold(x.casefold()) for x in (*markers,*MARKERS.get(fid,()))}:return None
  evidence.append(Evidence(condition='applicability',state='PASS',start=cstart+tailstart,end=cstart+len(content),text=tail))
 return evidence

def _body(fid,goal,stem,end):
 roles,pats,cm,subject,introducer=_patterns(fid,goal);pos=0;slots=[];ev=[]
 body=stem[:end].rstrip(' .;');end=len(body)
 sub=subject.match(body)
 if fid in PROTOCOL and not sub:return None
 if sub:
  pos=sub.end(); pos+=len(body[pos:])-len(body[pos:].lstrip())
  if fid in PROTOCOL:ev.append(Evidence(condition='protocol_scope',state='PASS',start=0,end=sub.end(),text=sub[0]))
 # Subject may be followed by a condition (noisy/noiseless), then an introducer.
 first=True
 while pos<end:
  if len(slots)+len(ev)>32:return None
  cmatch=cm.match(body,pos) if cm else None
  if cmatch and fid=='frame_time' and goal!=SPECS[fid][0] and fold(cmatch[0].casefold())=='phat lien tuc' and re.match(r'(?i)\s+trong\s+',body[cmatch.end():]):cmatch=None
  if cmatch:
   ev.append(Evidence(condition='applicability',state='PASS',start=pos,end=cmatch.end(),text=cmatch[0]));pos=cmatch.end()
  else:
   im=introducer.match(body,pos)
   if im and (first or (sub and not slots and ev)):
    pos=im.end();first=False;continue
   matches=[]
   for role,sem,p in pats:
    m=p.match(body,pos)
    if not m or (m.end()<end and not JOIN.match(body,m.end())):continue
    try:matches.append((m.end(),slot(stem,role,sem,*m.span('value'))))
    except (ValueError,TypeError,KeyError):continue
   if not matches:return None
   maxend=max(x[0] for x in matches);best=[x for e,x in matches if e==maxend]
   if len(set((x.role,x.start,x.end) for x in best))!=1:return None
   a=pos;pos=maxend;slots.append(best[0])
   ev.append(Evidence(condition='role:'+best[0].role,state='PASS',start=a,end=pos,text=stem[a:pos]))
   if fid=='frame_time' and goal!=SPECS[fid][0] and best[0].role=='time':
    prefix=body[max(0,best[0].start-24):best[0].start]
    mc=re.search(_alt(('phát liên tục trong',))+r'\s*$',prefix)
    if mc:
     a=max(0,best[0].start-24)+mc.start();b=max(0,best[0].start-24)+mc.end();ev.append(Evidence(condition='applicability',state='PASS',start=a,end=b,text=stem[a:b]))
  first=False
  if pos==end:break
  sep=JOIN.match(body,pos)
  if not sep:return None
  pos=sep.end()
  # A new data introducer after a conjunction is not allowed unless it is a known
  # same-object verb. The next token still must bind a quantity or condition.
  im=introducer.match(body,pos)
  if im and not (cm and cm.match(body,pos)):pos=im.end()
 if len(slots)!=len(roles) or {s.role for s in slots}!=roles:return None
 return slots,ev

def _compile_parts(stem,body_start,body_end,query_start,query_end):
 query=stem[query_start:query_end]; hits=[]
 for fid,(out,inputs,aliases,markers) in SPECS.items():
  for goal in (out,*inputs) if fid in INVERSE else (out,):
   qev=_query(fid,goal,query,query_start)
   if qev is None:continue
   body=stem[body_start:body_end]
   bound=_body(fid,goal,body,len(body))
   if bound is None:continue
   slots,ev=bound
   if body_start:
    slots=[x.model_copy(update={'start':x.start+body_start,'end':x.end+body_start}) for x in slots]
    ev=[x.model_copy(update={'start':x.start+body_start,'end':x.end+body_start}) for x in ev]
   ev+=qev
   if markers and not any(c.condition=='applicability' for c in ev):continue
   if fid=='frame_plus_propagation':
    # A graph is licensed only by explicitly bound scope/serial delay conditions.
    # A single stated rate is NOT taken as proof of constant rate.
    texts={fold(c.text.casefold()) for c in ev if c.condition=='applicability'}
    groups={'same_path':('một tuyến duy nhất','đi trên cùng tuyến'),'sequential_delays':('các trễ nối tiếp',),'constant_rate':('tốc độ bit không đổi',),'all_delays_explicit':('đã tính đủ các trễ khác',),'serialization_only':('thời gian phát chỉ tính đưa bit lên đường truyền',),'one_way':('lan truyền một chiều',)}
    # 'serialization_only' in the graph executor means the transmission node
    # is just serialization; this phrase confirms it. Other delays are explicit.
    if any(not texts.intersection(fold(x) for x in xs) for xs in groups.values()):continue
    ev+= [next(c for c in ev if c.condition=='applicability' and fold(c.text.casefold()) in {fold(x) for x in xs}).model_copy(update={'condition':k}) for k,xs in groups.items()]
   if fid in PROTOCOL:
    groups=PROTOCOL[fid][3]; texts={fold(c.text.casefold()) for c in ev if c.condition=='applicability'}
    if any(not texts.intersection(fold(x.casefold()) for x in xs) for xs in groups.values()):continue
    # Explicit scope, every role bound, and all group predicates satisfied. The
    # reference contract will verify domains before returning advisory result.
    from ..contract_reference import records
    # Bind each condition to its actual proof: protocol/target/slot, not a blanket flag.
    r=records('formulas')[fid]; proof=[]
    for cid in r['constraint_ids']:
     key=cid.split(':',1)[1]
     if key in groups:
      c=next(c for c in ev if c.condition=='applicability' and fold(c.text.casefold()) in {fold(x.casefold()) for x in groups[key]})
     elif key in ('load_only',):
      c=Evidence(condition='target_scope',state='PASS',start=query_start,end=query_end,text=query)
     elif key in ('equal_unit_loads','reserve_explicit','uart_settings_explicit'):
      # The bound roles explicitly denote per-device load/reserve/framing.
      roleset={'equal_unit_loads':('per_device',),'reserve_explicit':('reserve',),'uart_settings_explicit':('start','data','parity','stop')}[key]
      ss=[c for c in ev if c.condition in {'role:'+r for r in roleset}];a=min(c.start for c in ss);b=max(c.end for c in ss)
      c=Evidence(condition='typed_slot_scope',state='PASS',start=a,end=b,text=stem[a:b])
     elif key=='same_segment':c=next(c for c in ev if c.condition=='protocol_scope')
     else:raise ValueError('unmapped protocol gate')
     proof.append(c.model_copy(update={'condition':cid}))
    ev+=proof
   # Multiple distinct markers can be compatible; all are source-bound.
   try:hits.append(ReasoningIR(stem=stem,formula_id=fid,target=goal,entity='target_1',slots=tuple(slots),conditions=tuple(ev),route='graph' if fid=='frame_plus_propagation' else 'natural' if goal==out else 'inverse'))
   except ValueError:continue
 return hits[0] if len(hits)==1 else None


FIRST_JOIN=_phrase_rx(r'[,;]\s*(?:biết rằng|biết|cho biết|với dữ kiện)\s+')

def compile_semantic(raw):
 stem=norm(raw)
 if len(stem)>1500:return None
 # Both common grammatical orders; all remaining text must be parsed.
 boundaries=list(BOUNDARY.finditer(stem))
 hits=[]
 if boundaries:
  b=boundaries[-1]; x=_compile_parts(stem,0,b.start(),b.end(),len(stem))
  if x:hits.append(x)
 if QUERY_START.match(stem):
  matches=list(FIRST_JOIN.finditer(stem))
  if len(matches)==1:
   b=matches[0];x=_compile_parts(stem,b.end(),len(stem),0,b.start())
   if x:hits.append(x)
 return hits[0] if len(hits)==1 else None

def warmup_grammar():
 for fid,(out,inputs,_,_) in SPECS.items():
  for goal in (out,*inputs) if fid in INVERSE else (out,):
   _patterns(fid,goal)
