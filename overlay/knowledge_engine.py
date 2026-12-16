"""Offline, bounded, typed calculation and lookup. No benchmark data or executable expressions."""
import json,re,unicodedata
from pathlib import Path
from decimal import Decimal as D, localcontext, DecimalException
from fractions import Fraction
from dataclasses import dataclass
from collections import defaultdict
from itertools import product
N=r'(?:\d{1,3}(?:\.\d{3}){2,3}(?:,\d{1,9})?|\d{1,12}(?:[.,]\d{1,12})?)'
# dimension: length, time, bit, resistance; frequency and bit rate remain distinct.
DIM={'length':(1,0,0,0),'time':(0,1,0,0),'bits':(0,0,1,0),'rate':(0,-1,1,0),'speed':(1,-1,0,0),'frequency':(0,-1,0,0),'ratio':(0,0,0,0),'bits_per_tick':(0,0,1,0),'area':(2,0,0,0),'resistance':(0,0,0,1),'resistance_per_m':(-1,0,0,1)}
DIM={k:v+(0,) for k,v in DIM.items()}; DIM['voltage']=(0,0,0,0,1)
UNITS={'v':('voltage','1'),'mv':('voltage','.001'),'min':('time','60'),'phút':('time','60'),'h':('time','3600'),'giờ':('time','3600'),'m':('length','1'),'km':('length','1000'),'mm':('length','.001'),'μm':('length','.000001'),'um':('length','.000001'),'s':('time','1'),'ms':('time','.001'),'μs':('time','.000001'),'us':('time','.000001'),'ns':('time','.000000001'),'bit':('bits','1'),'byte':('bits','8'),'bit/s':('rate','1'),'bps':('rate','1'),'kbit/s':('rate','1000'),'kbps':('rate','1000'),'mbit/s':('rate','1000000'),'mbps':('rate','1000000'),'gbit/s':('rate','1000000000'),'m/s':('speed','1'),'km/s':('speed','1000'),'hz':('frequency','1'),'khz':('frequency','1000'),'mhz':('frequency','1000000'),'ghz':('frequency','1000000000'),'mm²':('area','.000001'),'ω/m':('resistance_per_m','1'),'ω':('resistance','1'),'':('ratio','1')}
# NFC then casefold (µ and μ unify).
def norm(s):return unicodedata.normalize('NFC',s).casefold().strip()
U='|'.join(re.escape(k) for k in sorted(UNITS,key=len,reverse=True) if k)
def number(s):
 # Vietnamese convention: grouped thousands ending in .000, repeated grouping, or grouping plus decimal comma.
 # A single nonzero ambiguous group such as 1.234 is rejected rather than silently interpreted.
 if re.fullmatch(r'[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?',s):
  if s.count('.')>1 or ',' in s or s.endswith('.000'):s=s.replace('.','')
  else:raise ValueError('ambiguous thousands/decimal separator')
 return D(s.replace(',','.'))
def quantity(s):
 s=norm(s).replace('$\\omega$', 'ω').replace('$\\mu$m','μm').replace('\\omega','ω').replace('\\mu','μ').replace('$','')
 m=re.fullmatch(r'('+N+r')\s*('+U+r')?\s*\.?',s)
 if not m:return None
 u=m[2] or '';kind,scale=UNITS[u];return kind,number(m[1])*D(scale)
@dataclass(frozen=True)
class Value:
 value:D
 dim:str
 trace:tuple

def dim_eval(node,inputs):
 if isinstance(node,str):return DIM[inputs[node]]
 op,*args=node
 ds=[dim_eval(a,inputs) for a in args]
 if op=='one' and not args:return DIM['ratio']
 if op=='sqrt' and len(ds)==1:
  return tuple(Fraction(x,2) for x in ds[0])
 if op in ('mul','div') and len(ds)==2:return tuple(a+b if op=='mul' else a-b for a,b in zip(*ds))
 raise ValueError('invalid AST')
def evaluate(node,values):
 if isinstance(node,str):return values[node].value
 op,*args=node
 if op=='one' and not args:return D(1)
 x=[evaluate(a,values) for a in args]
 if op=='sqrt' and len(x)==1:return x[0].sqrt()
 if op=='mul' and len(x)==2:return x[0]*x[1]
 if op=='div' and len(x)==2:return x[0]/x[1]
 raise ValueError('invalid AST')
class Store:
 def __init__(self,path=None):
  self.records=json.loads(Path(path or Path(__file__).with_name('knowledge.json')).read_text());self.by_target=defaultdict(list);self.by_fact=defaultdict(list);self.by_record={};ids=set()
  for r in self.records:
   if r['id'] in ids:raise ValueError('duplicate record')
   ids.add(r['id'])
   if r['status'] not in ('verified','candidate','rejected'):raise ValueError('invalid status')
   if r['status']!='verified':continue
   if not r['source'].get('pdf_page') or not r['source'].get('block_id'):raise ValueError('missing provenance')
   self.by_record[r['id']]=r
   if r['kind']=='formula':
    if dim_eval(r['ast'],r['inputs'])!=DIM[r['dimension']]:raise ValueError('dimension mismatch '+r['id'])
    self.by_target[r['target']].append(r)
   elif r['kind'] in ('fact','table'):
    if r['dimension'] not in DIM or not D(r['value']).is_finite():raise ValueError('invalid fact')
    self.by_fact[(r['subject'],r['target'])].append(r)
   elif r['kind'] not in ('rule','diagram'):raise ValueError('unknown record kind')
 def fact(self,subject,target):
  return [Value(D(r['value']),r['dimension'],({'record':r['id'],'source':r['source'],'value':r['value']},)) for r in self.by_fact.get((subject,target),[])]
 def solve(self,target,known,scope=(),depth=5,max_plans=8,max_expansions=48,bindings=None):
  expansions=0; exhausted=False
  def visit(t,d,seen):
   nonlocal expansions,exhausted
   if t in known:return [known[t]]
   if bindings and t in bindings:
    facts=self.fact(bindings[t],t)
    if facts:return facts
   if t in seen:return []
   if d<=0:exhausted=True;return []
   plans=[]
   for f in self.by_target.get(t,[]):
    if not set(f.get('conditions',[]))<=set(scope):continue
    expansions+=1
    if expansions>max_expansions:exhausted=True;return []
    keys=list(f['inputs']);vals=[visit(k,d-1,seen|{t}) for k in keys]
    for combo in product(*vals):
     if len(plans)>=max_plans:exhausted=True;return []
     if any(v.dim!=f['inputs'][k] or v.value<=0 for k,v in zip(keys,combo)):continue
     try:
      with localcontext() as ctx:
       ctx.prec=40;value=evaluate(f['ast'],dict(zip(keys,combo)))
      if not value.is_finite() or value<=0:continue
     except (DecimalException,ValueError):continue
     trace=tuple(x for v in combo for x in v.trace)+({'record':f['id'],'source':f['source'],'target':t,'value':str(value),'inputs':{k:str(v.value) for k,v in zip(keys,combo)}},)
     plans.append(Value(value,f['dimension'],trace))
   return plans
  vals=visit(target,depth,set())
  if exhausted:return 'budget',None
  if not vals:return 'incomplete',None
  if len({(v.value,v.dim) for v in vals})!=1:return 'conflict',None
  return 'solved',vals[0]
STORE=Store()
# Narrow, compositional language grammar. Each clause must be consumed. No guesses from choices.
ALIASES={'chu kỳ bit':'bit_period','thời gian bit':'bit_period','tốc độ bit':'bit_rate','tốc độ truyền bit':'bit_rate','thời gian lan truyền tín hiệu':'propagation_time','thời gian lan truyền':'propagation_time','vận tốc lan truyền tín hiệu':'signal_speed','tốc độ lan truyền tín hiệu':'signal_speed','thời gian truyền toàn bộ số bit':'transmission_time','thời gian truyền bức điện':'transmission_time','tỷ số thời gian lan truyền trên chu kỳ bit':'propagation_ratio','tỉ số thời gian lan truyền trên chu kỳ bit':'propagation_ratio'}
FIELDS={'tốc độ bit':('bit_rate','rate'),'tốc độ truyền bit':('bit_rate','rate'),'tốc độ truyền':('bit_rate','rate'),'chiều dài cáp':('distance','length'),'chiều dài dây dẫn':('distance','length'),'chiều dài':('distance','length'),'vận tốc lan truyền tín hiệu':('signal_speed','speed'),'tốc độ lan truyền tín hiệu':('signal_speed','speed'),'chu kỳ bit':('bit_period','time'),'thời gian bit':('bit_period','time'),'thời gian lan truyền':('propagation_time','time'),'thời gian lan truyền tín hiệu':('propagation_time','time'),'số bit':('bit_count','bits'),'tần số nhịp':('clock_frequency','frequency'),'số bit mỗi nhịp':('bits_per_tick','bits'),'hằng số điện môi':('epsilon','ratio'),'hệ số giảm tốc độ':('velocity_factor','ratio')}
BLOCK=re.compile(r'\b(?:không đúng|sai|ngoại trừ|khứ hồi|hai chiều|phản xạ|nhiều đoạn|overhead|xấp xỉ|làm tròn|tối đa|tối thiểu|trễ xử lý|tổng cộng)\b')
def text(q):
 from ai4industry.competition import strip_type_tag
 s=norm(strip_type_tag(q['question']));return re.sub(r'^\s*\(chọn (?:1|một|nhiều) đáp án\)\s*','',s,count=1)
def parse_task(s,allow_table):
 if BLOCK.search(s):return None
 # Explicit labeled facts; grammar allows reordered clauses, decimal comma and SI units.
 m=re.fullmatch(r'(.+?)[.!;]\s*(?:hãy tính|tính|xác định)\s+(.+?)\s*(?:là bao nhiêu)?\s*\?',s)
 if not m:return None
 target=ALIASES.get(m[2].strip());known={'one_bit':STORE.fact('definition','one_bit')[0]};scope=set();clauses=re.split(r';\s*|,\s+(?=[^\d])',m[1]);subject=None
 if m[2].strip()=='điện trở của một dây':target='wire_resistance'
 if not target:return None
 for raw in clauses:
  c=re.sub(r'^(?:cho |biết |có )','',raw.strip())
  if c in ('cáp có lớp cách ly polyethylen','cáp có lớp cách ly polyethylene','điện môi không từ tính'):
   scope.add('dielectric');subject='polyethylene' if 'polyeth' in c else subject;continue
  if c=='truyền một chiều':scope.add('one_way');continue
  if c=='không tính thời gian lan truyền':scope.add('serialization_only');continue
  a=re.fullmatch(r'cáp stp awg (20|22|24|26|28)',c)
  if a and allow_table:subject='awg_'+a[1];scope.add('single_wire');continue
  found=False
  for alias,(key,dim) in sorted(FIELDS.items(),key=lambda kv:-len(kv[0])):
   if not c.startswith(alias+' '):continue
   v=quantity(re.sub(r'^(?:=|là)\s*','',c[len(alias):].strip()))
   if not v or v[0]!=dim or v[1]<=0:return None
   if key=='bits_per_tick':dim='bits_per_tick'
   if key in known:return None
   known[key]=Value(v[1],dim,({'given':alias,'value':str(v[1])},));found=True;break
  if not found:return None
 if subject=='polyethylene' and 'epsilon' not in known and allow_table:
  vs=STORE.fact(subject,'epsilon');
  if len(vs)==1:known['epsilon']=vs[0]
 if 'epsilon' in known and known['epsilon'].value<1:return None
 if 'velocity_factor' in known and known['velocity_factor'].value>1:return None
 if 'dielectric' in scope:
  vs=STORE.fact('vacuum','light_speed');
  if len(vs)==1:known['light_speed']=vs[0]
 if subject and subject.startswith('awg_'):
  vs=STORE.fact(subject,'resistance_per_m');
  if len(vs)==1:known['resistance_per_m']=vs[0]
 return target,known,scope

def match(q,v):
 # Numeric only; no approximate nearest choice or partial explanation matching.
 vals={k:quantity(s) for k,s in q['options'].items()}
 if any(x is None or DIM[x[0]]!=DIM[v.dim] for x in vals.values()):return None
 keys=[k for k,x in vals.items() if x[1]==v.value]
 return keys[0] if len(keys)==1 else None

def lookup(s):
 m=re.fullmatch(r'(?:theo bảng 3\.1, )?(tiết diện dây|đường kính dây|điện trở trên một mét dây) của (?:cáp )?stp awg (20|22|24|26|28) (?:là bao nhiêu|bằng bao nhiêu)\?',s)
 if m:return STORE.fact('awg_'+m[2],{'tiết diện dây':'wire_area','đường kính dây':'wire_diameter','điện trở trên một mét dây':'resistance_per_m'}[m[1]])
 m=re.fullmatch(r'(?:theo bảng 3\.2, )?(đường kính trong|đường kính ngoài|đường kính lõi|đường kính lớp bọc) của sợi (?:quang )?(đơn chế độ|đa chế độ hệ số bước|đa chế độ hệ số dốc) (?:là bao nhiêu|bằng bao nhiêu)\?',s)
 if m:return STORE.fact({'đơn chế độ':'smf','đa chế độ hệ số bước':'mmf_step','đa chế độ hệ số dốc':'mmf_gradient'}[m[2]],'inner_diameter' if m[1] in ('đường kính trong','đường kính lõi') else 'outer_diameter')
 return []
def registry_candidate(q,formula=True,facts=True):
 if q.get('description') or q['question_type']!='single_choice':return {'status':'unsupported'}
 s=text(q)
 if len(s)>600 or BLOCK.search(s):return {'status':'unsupported'}
 vs=lookup(s) if facts else []
 if len(vs)==1:status,v='solved',vs[0]
 elif len(vs)>1:return {'status':'conflict'}
 elif formula:
  task=parse_task(s,facts)
  if not task:return {'status':'unsupported'}
  target,known,scope=task
  # Check supplied independent quantities against any derivable alternative.
  for key,val in known.items():
   if key not in STORE.by_target:continue
   alt,other=STORE.solve(key,{k:x for k,x in known.items() if k!=key},scope)
   if alt=='conflict' or (alt=='solved' and other.value!=val.value):return {'status':'conflict'}
  status,v=STORE.solve(target,known,scope)
 else:return {'status':'unsupported'}
 if status!='solved':return {'status':status}
 a=match(q,v)
 if not a:return {'status':'ambiguous_or_unmatched','value':str(v.value),'derivation':v.trace}
 return {'status':'solved','answer':a,'rule':'structured_v29','value':str(v.value),'dimension':v.dim,'derivation':v.trace}

# Source-grounded natural language adapters: match complete intent/data patterns, then
# invoke the same registry rather than inserting per-question arithmetic or answers.
def given(key,raw):
 v=quantity(raw)
 if not v or v[1]<=0:return None
 dim,num=v
 if key=='bits_per_tick':
  if dim!='bits' or num!=num.to_integral_value():return None
  dim='bits_per_tick'
 return Value(num,dim,({'given':key,'value':str(num)},))
def from_values(target,pairs,scope=(),bindings=None,extra=None):
 known={'one_bit':STORE.fact('definition','one_bit')[0]}
 for key,raw in pairs.items():
  v=given(key,raw)
  if v is None:return 'unsupported',None
  known[key]=v
 known.update(extra or {})
 return STORE.solve(target,known,scope,bindings=bindings)
def format_result(v,a,rule='structured_v29'):
 return {'status':'solved','answer':a,'rule':rule,'value':str(v.value),'dimension':v.dim,'derivation':v.trace}
def checked_result(q,stat,v):
 if stat!='solved':return {'status':stat}
 a=match(q,v)
 return format_result(v,a) if a else {'status':'ambiguous_or_unmatched','value':str(v.value),'derivation':v.trace}
def record_trace(id):
 r=STORE.by_record[id];return {'record':id,'source':r['source'],'value':r['value']}
RATE=r'('+N+r')\s*(bit/s|bps|kbit/s|kbps|mbit/s|mbps|gbit/s)'
LENGTH=r'('+N+r')\s*(km|m)'
FREQ=r'('+N+r')\s*(hz|khz|mhz|ghz)'
def natural_formula(q,s,allow_facts):
 m=re.fullmatch(r'(?:một )?(?:đường truyền(?: số)?|kênh(?: truyền)?|hệ thống truyền dữ liệu)\s+(?:hoạt động|truyền|làm việc)\s+(?:ở )?tốc độ (?:bit )?'+RATE+r'\.\s*(?:theo (?:định nghĩa|công thức) thời gian bit(?: của giáo trình)?,\s*)?(?:mỗi bit kéo dài bao lâu|chu kỳ bit (?:là|bằng) bao nhiêu|thời gian bit (?:là|bằng) bao nhiêu)\?',s)
 if m:return checked_result(q,*from_values('bit_period',{'bit_rate':m[1]+m[2]}))
 m=re.fullmatch(r'(?:một )?(?:hệ truyền dữ liệu|hệ thống truyền thông|hệ thống truyền dữ liệu) (?:gửi|truyền) ('+N+r') bit (?:trong )?mỗi nhịp (?:có|với) tần số '+FREQ+r'\.\s*(?:theo công thức tốc độ bit(?: của giáo trình)?,\s*)?tốc độ (?:truyền|bit) (?:bằng|là) bao nhiêu\?',s)
 if m:return checked_result(q,*from_values('bit_rate',{'bits_per_tick':m[1]+' bit','clock_frequency':m[2]+m[3]}))
 m=re.fullmatch(r'tín hiệu truyền một chiều qua '+LENGTH+r' cáp\.\s*(?:dùng|sử dụng|áp dụng) (?:công thức )?gần đúng t_?s\s*\(giây\)\s*=\s*l\s*\(mét\)\s*/\s*200[. ]?000[. ]?000(?: trong giáo trình)?,\s*thời gian lan truyền (?:là|bằng) bao nhiêu\?',s)
 if m and allow_facts:return checked_result(q,*from_values('propagation_time',{'distance':m[1]+m[2]},('one_way','textbook_pe_approx'),{'approx_signal_speed':'polyethylene'}))
 # Explicit scope: material + supplied dielectric constant + length + rate.
 # For the textbook polyethylene approximation, require both exact physics and the
 # textbook's stated 200 Mm/s approximation to agree after displayed rounding.
 m=re.fullmatch(r'(?:một )?tuyến cáp(?: truyền thông công nghiệp)? (?:dùng|sử dụng) cáp cách điện polyethylen(?:e)?\s*\(\s*ε\s*=\s*('+N+r')\s*\) có chiều dài(?: l\s*=)?\s*'+LENGTH+r',\s*tốc độ truyền bit(?: v\s*=)?\s*'+RATE+r'(?:\s*\(mỗi nhịp truyền 1 bit\))?\.\s*(?:tỷ số|tỉ số) giữa thời gian lan truyền tín hiệu trên toàn tuyến\s*\(ts\) và chu kỳ của một bit\s*\(tb\) (?:bằng|là) bao nhiêu\?',s)
 if m and allow_facts and number(m[1])==STORE.fact('polyethylene','epsilon')[0].value:
  pairs={'epsilon':m[1],'distance':m[2]+m[3],'bit_rate':m[4]+m[5]}
  scope=('dielectric','one_way');bindings={'light_speed':'vacuum'}
  st,exact=from_values('propagation_ratio',pairs,scope,bindings)
  sa,approx=from_values('propagation_ratio',{'distance':m[2]+m[3],'bit_rate':m[4]+m[5]},('one_way','textbook_pe_approx'),{'approx_signal_speed':'polyethylene'})
  if st!=sa or st!='solved':return {'status':'incomplete'}
  st,ts=from_values('propagation_time',pairs,scope,bindings);sa,tas=from_values('propagation_time',{'distance':m[2]+m[3]},('one_way','textbook_pe_approx'),{'approx_signal_speed':'polyethylene'})
  sb,tb=from_values('bit_period',{'bit_rate':m[4]+m[5]})
  if (st,sa,sb)!=('solved','solved','solved'):return {'status':'incomplete'}
  from decimal import ROUND_HALF_UP
  def rounded_equals(value,raw,scale):
   n=number(raw);return (value/D(scale)).quantize(D(1).scaleb(n.as_tuple().exponent),rounding=ROUND_HALF_UP)==n
  matches=[]
  for a,o in q['options'].items():
   o=norm(o);p=re.fullmatch(r'('+N+r')\s*\(\s*(?:nghĩa là\s*)?ts\s*=\s*('+N+r')\s*(s|ms|μs|us|ns)\s+và\s+tb\s*=\s*('+N+r')\s*(s|ms|μs|us|ns)\s*\)\.?',o)
   if not p:return {'status':'unsupported'}
   if rounded_equals(exact.value,p[1],'1') and approx.value==number(p[1]) and rounded_equals(ts.value,p[2],UNITS[p[3]][1]) and tas.value==number(p[2])*D(UNITS[p[3]][1]) and tb.value==number(p[4])*D(UNITS[p[5]][1]):matches.append(a)
  if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
  return format_result(Value(approx.value,'ratio',exact.trace+approx.trace),'%s'%matches[0],'pe_approx_agreement')
 # Formula with explicit continuous frames, residual error rate and rounding instruction.
 m=re.fullmatch(r'(?:một )?trạm (?:gửi|truyền) liên tục các bức điện dài ('+N+r') bit trên kênh có tốc độ '+RATE+r'\.\s*nếu (?:tỉ|tỷ) lệ lỗi còn lại r\s*=\s*10([⁻-])([⁰¹²³⁴⁵⁶⁷⁸⁹0-9]+),\s*(?:dùng|áp dụng) t_mtbf\s*=\s*n/\(v\s*[×*]\s*r\) và làm tròn đến (phút|giây) gần nhất,\s*thời gian trung bình giữa hai lần lỗi là bao lâu\?',s)
 if m:
  exp=int(m[5].translate(str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹','0123456789')))
  if not 1<=exp<=18:return {'status':'unsupported'}
  r=D(10)**-exp
  stat,v=from_values('mtbf',{'bit_count':m[1]+' bit','bit_rate':m[2]+m[3]},('continuous_frames',),extra={'residual_error_rate':Value(r,'ratio',({'given':'R','value':str(r)},))})
  if stat!='solved':return {'status':stat}
  from decimal import ROUND_HALF_UP
  scale=D(60) if m[6]=='phút' else D(1);rounded=(v.value/scale).quantize(D(1),rounding=ROUND_HALF_UP)*scale
  return checked_result(q,stat,Value(rounded,v.dim,v.trace+({'rounding':m[6],'value':str(rounded)},)))
 return None

FIBER={'đơn chế độ':'smf','đa chế độ hệ số bước':'mmf_step','đa chế độ hệ số dốc':'mmf_gradient'}
def structured_fact(q,s,allow_formula=True):
 # Fact matching requires unambiguous attributes, exact scope and complete option parsing.
 if q['question_type']=='single_choice':
  if re.fullmatch(r'điện trở đặc tính(?: tiêu chuẩn| thường gặp)? của (?:cáp )?(?:đôi dây xoắn )?stp và utp(?: được nêu trong mục 3\.1\.1)? (?:là|bằng) bao nhiêu\?',s):
   return checked_result(q,'solved',STORE.fact('stp_utp','characteristic_resistance')[0])
  m=re.fullmatch(r'(?:theo bảng 4\.1, )?chiều dài tối đa (?:của )?một đoạn mạng profibus (?:trên|dùng) cáp stp loại a ở tốc độ '+RATE+r' (?:là|bằng) bao nhiêu\?',s)
  if m:
   v=quantity(m[1]+m[2]);vs=STORE.fact('profibus_a_'+str(int(v[1])),'segment_length') if v[1]==v[1].to_integral_value() else []
   if len(vs)==1:return checked_result(q,'solved',vs[0])
  m=re.fullmatch(r'trong profibus trên cáp stp loại a, tốc độ truyền (?:là|bằng) '+RATE+r'\.\s*có (\d{1,2}) bộ lặp mắc nối tiếp, tạo thành (\d{1,2}) đoạn mạng\.\s*giả sử mỗi đoạn đạt chiều dài tối đa theo bảng 4\.1, tổng chiều dài các đoạn là bao nhiêu\?',s)
  if m and allow_formula:
   n,segs=int(m[3]),int(m[4]);v=quantity(m[1]+m[2]);limit=STORE.fact('profibus_a','max_repeaters')[0]
   if n<=limit.value and segs==n+1 and v[1]==v[1].to_integral_value():
    return checked_result(q,*from_values('network_length',{'segment_count':str(segs)},('profibus_stp_a','all_segments_at_max'),{'segment_length':'profibus_a_'+str(int(v[1]))}))
  m=re.fullmatch(r'trong chuẩn rs-422(?: \(bảng 2\.3\))?, phạm vi truyền dẫn tối đa không cần bộ lặp và điện áp chế độ chung v_cm tối thiểu/tối đa cho phép là bao nhiêu\?',s)
  if m:
   refs=[STORE.fact('rs422',x)[0] for x in ('max_length','cm_min','cm_max')];matches=[]
   for a,o in q['options'].items():
    p=re.fullmatch(r'('+N+r')\s*(?:mét|m);\s*v_cm từ\s*(-?'+N+r')\s*v\s*đến\s*(-?'+N+r')\s*v\.?',norm(o))
    if not p:return {'status':'unsupported'}
    if [number(x) for x in p.groups()]==[v.value for v in refs]:matches.append(a)
   if len(matches)==1:return {'status':'solved','answer':matches[0],'rule':'structured_table_tuple','derivation':tuple(t for v in refs for t in v.trace)}
 if q['question_type']=='multi_answer':
  m=re.fullmatch(r'theo bảng (?:3\.2|thông số cáp quang), các cặp loại sợi\s*[–—-]\s*đường kính (trong|ngoài) nào đúng\?\s*(?:\(chọn tất cả phương án đúng\.\))?',s)
  if m:
   target='inner_diameter' if m[1]=='trong' else 'outer_diameter';chosen=[];checks=[]
   for a,o in q['options'].items():
    p=re.fullmatch(r'(?:sợi )?('+'|'.join(FIBER)+r')\s*[–—-]\s*(.+)',norm(o))
    if not p:return {'status':'unsupported'}
    v=quantity(p[2]);vs=STORE.fact(FIBER[p[1]],target)
    if not v or v[0]!='length' or len(vs)!=1:return {'status':'incomplete'}
    good=v[1]==vs[0].value;checks.append({'option':a,'supported':good,'evidence':vs[0].trace})
    if good:chosen.append(a)
   if chosen:return {'status':'solved','answer':','.join(sorted(chosen)),'rule':'structured_option_checks','derivation':tuple(checks)}
 if q['question_type']=='true_false':
  s=re.sub(r'^nhận định sau đúng hay sai\?\s*','',s).rstrip('.')
  m=re.fullmatch(r'điện trở trên (?:một )?mét của awg (20|22|24|26|28) (cao hơn|thấp hơn|bằng) awg (20|22|24|26|28) theo bảng(?: 3\.1)?',s)
  if m:
   x,y=[STORE.fact('awg_'+a,'resistance_per_m')[0] for a in (m[1],m[3])];yes={'cao hơn':x.value>y.value,'thấp hơn':x.value<y.value,'bằng':x.value==y.value}[m[2]]
   return {'status':'solved','answer':str(yes),'rule':'structured_table_comparison','derivation':x.trace+y.trace}
 return None

def structured_rule(q,s):
 if q['question_type']=='single_choice':
  # Explicit same-format standard CAN identifier arbitration. Scope checked before options.
  ids=re.findall(r'\b0x[0-9a-f]+\b',s)
  m_can=re.fullmatch(r'hai (?:trạm|nút) can (?:bắt đầu )?(?:phát|gửi) đồng thời (?:các |hai )?khung (?:chuẩn|tiêu chuẩn|11 bit) (?:với|có) (?:mã căn cước|mã định danh|id) 0x[0-9a-f]+ và 0x[0-9a-f]+\.\s*(?:dựa vào (?:ô )?phân xử trong hình \d+\.\d+ và )?(?:quy tắc rằng |biết |cho biết )?bit trội (?:là|bằng) 0[,.;]\s*(?:trạm|nút) nào (?:giữ quyền phát|thắng phân xử|được ưu tiên phát)(?: sau khi so sánh đến bit đầu tiên khác nhau)?\?',s)
  if m_can and len(ids)==2 and len(set(ids))==2:
   nums=[int(i,16) for i in ids]
   if len(set(nums))!=2 or any(not 0<=i<2048 for i in nums):return {'status':'unsupported'}
   winner=min(nums);chosen=[];seen=set()
   for a,o in q['options'].items():
    o=norm(o);p=re.fullmatch(r'(?:trạm|nút)(?:\s+có)?\s+(?:mã căn cước|id|mã định danh)\s+(0x[0-9a-f]+)\.?',o)
    if p:
     value=int(p[1],16);seen.add(value)
     if value not in nums:return {'status':'unsupported'}
     if value==winner:chosen.append(a)
    elif not re.fullmatch(r'(?:cả hai trạm đều dừng phát và thử lại ngẫu nhiên|không thể xác định(?: nếu chưa biết dữ liệu trong khung)?|cả hai(?: trạm)? (?:cùng|đều) thắng phân xử)\.?',o):return {'status':'unsupported'}
   if seen==set(nums) and len(chosen)==1:return {'status':'solved','answer':chosen[0],'rule':'can_arbitration','derivation':(record_trace('can_priority'),{'given_ids':nums,'winning_id':winner})}
  # Diagram-derived edge; all answer options must be recognizable edge predicates.
  m=re.fullmatch(r'(?:trong hình 2\.28(?: về mã manchester-ii và afp)?, )?sườn nào ở giữa chu kỳ bit biểu diễn bit ([01]) theo manchester-ii\?',s)
  if m:
   rec=record_trace('manchester2_bit'+m[1]);allowed={'sườn lên','sườn xuống','không có sườn giữa bit','hai sườn cùng chiều'};opts={k:norm(v).rstrip('.') for k,v in q['options'].items()}
   if all(v in allowed for v in opts.values()):
    keys=[a for a,v in opts.items() if v==rec['value']]
    if len(keys)==1:return {'status':'solved','answer':keys[0],'rule':'diagram_edge','derivation':(rec,)}
 if q['question_type']=='true_false':
  s=re.sub(r'^nhận định sau đúng hay sai\?\s*','',s).rstrip('.')
  m=re.fullmatch(r'tần số (?:cao|lớn) nhất của tín hiệu rz (bằng|cao hơn|thấp hơn|không bằng) tần số nhịp bus(?: theo (?:sách|giáo trình))?',s)
  if m:return {'status':'solved','answer':str(m[1]=='bằng'),'rule':'rz_frequency_relation','derivation':(record_trace('rz_frequency'),)}
  m=re.fullmatch(r'điện áp chênh lệch (dương|âm) giữa hai dây a và b tương ứng với logic ([01]) trong chuẩn rs-422',s)
  if m:
   rec=record_trace('rs422_positive' if m[1]=='dương' else 'rs422_negative')
   return {'status':'solved','answer':str(m[2]==rec['value']),'rule':'rs422_polarity','derivation':(rec,)}
 return None

def _candidate(q,formula=True,facts=True,rules=True):
 if q.get('description') or q['question_type'] not in ('single_choice','true_false','multi_answer'):return {'status':'unsupported'}
 s=text(q)
 if len(s)>650:return {'status':'unsupported'}
 if rules:
  r=structured_rule(q,s)
  if r:return r
 if facts:
  r=structured_fact(q,s,formula)
  if r:return r
 if formula and q['question_type']=='single_choice':
  r=natural_formula(q,s,facts)
  if r:return r
 return registry_candidate(q,formula,facts)

def candidate(q,formula=True,facts=True,rules=True):
 try:return _candidate(q,formula,facts,rules)
 except (ValueError,DecimalException,OverflowError):return {'status':'ambiguous_or_invalid_quantity'}
