"""Source-only scoped formula graph. Exact rational arithmetic, bounded inverse closure.
No eval, no benchmark IDs, no nearest-choice. Unresolved -> original inference.
"""
import json,re,unicodedata,math
from fractions import Fraction as F
from pathlib import Path
from decimal import DecimalException
import knowledge_engine as k
P=Path(__file__).parent
KB=json.loads((P/'advanced_formula_kb.json').read_text())
Q=KB['quantities']; R=KB['relations']; S=KB['scopes']
class Unresolved(Exception):pass

def variables(x):
 if isinstance(x,str):return {x}
 if x[0]=='const':return set()
 return set().union(*(variables(a) for a in x[1:]))
def occurrences(x,t):
 if isinstance(x,str):return int(x==t)
 if x[0]=='const':return 0
 return sum(occurrences(a,t) for a in x[1:])
# Count, bits and bytes are parsed separately. For algebraic dimensions they are counts;
# their physical interpretation is checked at the quantity boundary, not inferred from symbols.
DIMS={'time':(0,1),'rate':(0,-1),'frequency':(0,-1),'speed':(1,-1),'length':(1,0),'ratio':(0,0),'count':(0,0),'bits':(0,0),'bytes':(0,0)}
def dimension(x):
 if isinstance(x,str):return DIMS[Q[x]['dimension']]
 op,*a=x
 if op=='const':return (0,0)
 d=list(map(dimension,a))
 if op in ('add','sub'):
  if d[0]!=d[1]:raise ValueError('dimension mismatch')
  return d[0]
 if op in ('mul','div'):return tuple(i+j if op=='mul' else i-j for i,j in zip(*d))
 if op in ('sqrt','floor_plus_one','max0') and d[0]==(0,0):return (0,0)
 raise ValueError('unsupported dimension')
for r in R:
 if r['status']!='verified' or dimension(r['expression'])!=DIMS[Q[r['target']]['dimension']]:raise ValueError(r['id'])

def bounded(v):
 if max(v.numerator.bit_length(),v.denominator.bit_length())>512:raise Unresolved('arithmetic bound')
 return v

def evaluate(x,values):
 if isinstance(x,str):return values[x]
 op,*a=x
 if op=='const':return F(a[0])
 v=[evaluate(i,values) for i in a]
 if op=='add':z=v[0]+v[1]
 elif op=='sub':z=v[0]-v[1]
 elif op=='mul':z=v[0]*v[1]
 elif op=='div':z=v[0]/v[1]
 elif op=='sqrt':
  if v[0]<0:raise Unresolved('negative sqrt')
  n,d=math.isqrt(v[0].numerator),math.isqrt(v[0].denominator)
  if n*n!=v[0].numerator or d*d!=v[0].denominator:raise Unresolved('irrational result')
  z=F(n,d)
 elif op=='floor_plus_one':z=F(v[0]//1+1)
 elif op=='max0':z=max(F(0),v[0])
 else:raise Unresolved('unsupported expression')
 return bounded(z)

def isolate(x,t,y):
 """Invert a single occurrence of t. No polynomial root guessing."""
 if x==t:return y
 if isinstance(x,str) or occurrences(x,t)!=1:raise Unresolved('not uniquely invertible')
 op,*a=x
 if op=='sqrt':return isolate(a[0],t,['mul',y,y])
 if len(a)!=2:raise Unresolved('noninvertible')
 left=t in variables(a[0]);unknown=a[0] if left else a[1];known=a[1] if left else a[0]
 if op=='add':next_y=['sub',y,known]
 elif op=='sub':next_y=['add',y,known] if left else ['sub',known,y]
 elif op=='mul':next_y=['div',y,known]
 elif op=='div':next_y=['mul',y,known] if left else ['div',known,y]
 else:raise Unresolved('unsupported inverse')
 return isolate(unknown,t,next_y)

def valid(name,v):
 d=Q[name]['domain'];
 if abs(v)>10**20:return False
 if d=='positive':return v>0
 if d=='positive_integer':return v>0 and v.denominator==1
 if d=='nonnegative_integer':return v>=0 and v.denominator==1
 if d=='unit':return 0<=v<=1
 if d=='unit_positive':return 0<v<=1
 if d=='at_least_one':return v>=1
 return False

def norm(s):return unicodedata.normalize('NFC',s).casefold().strip()
# Strict unit grammar. Keep bit/byte capitalization meaningful in rate units.
UNIT={u:(dim,F(scale)) for u,(dim,scale) in k.UNITS.items() if u}
UNIT.update({'bits':('bits',F(1)),'bytes':('bits',F(8)),'octet':('bits',F(8)), 'octets':('bits',F(8)), 'bức điện':('count',F(1)),'khung':('count',F(1)),'lần':('count',F(1)),'bit/nhịp':('count',F(1)),'s/bit':('time',F(1)),'ms/bit':('time',F(1,1000)),'μs/bit':('time',F(1,1000000)),'us/bit':('time',F(1,1000000)),'ns/bit':('time',F(1,1000000000))})
NUM=r'(?:\d{1,12}(?:[.,]\d{1,12})?|\d{1,3}(?:\.\d{3}){2,3}(?:,\d{1,9})?)'
def quantity(raw,name):
 dim=Q[name]['dimension'];s=unicodedata.normalize('NFC',raw.strip()).replace('µ','μ');
 if dim=='ratio' and re.fullmatch(r'\d{1,12}\s*/\s*[1-9]\d{0,11}',s):return F(*map(int,s.split('/')))
 m=re.fullmatch(r'([+-]?)\s*('+NUM+r')(?:\s*(?:[eE]\s*([+-]?\d{1,2})|(?:×|\*|·)\s*10\s*\^\s*([+-]?\d{1,2})|\^\s*([+-]?\d{1,2})))?\s*(.*?)',s)
 if not m:raise Unresolved('invalid number')
 value=F(k.number(m[2]))*(-1 if m[1]=='-' else 1)
 exp=m[3] or m[4] or m[5]
 if exp is not None:
  if abs(int(exp))>20 or (m[5] and value!=10):raise Unresolved('exponent')
  value=(F(10)**int(exp))*(-1 if m[1]=='-' else 1) if m[5] else value*F(10)**int(exp)
 u=m[6].strip();low=norm(u)
 if dim=='ratio' and low=='%':return value/100
 if not low:
  if dim in ('ratio','count'):return value
  raise Unresolved('missing unit')
 if dim=='bytes' and low in ('byte','bytes','octet','octets'):return value
 if dim=='rate' and re.search(r'B(?:/s|ps)$',u):raise Unresolved('byte rate not bit rate')
 if dim=='count' and name in ('per_tick','hd','detect') and low in ('bit','bits'):return value
 if low not in UNIT:raise Unresolved('unknown unit')
 actual,scale=UNIT[low]
 if actual!=dim:raise Unresolved('dimension mismatch')
 # bit-per-second vs bytes-per-second are deliberately not converted implicitly.
 return bounded(value*scale)

def rules(scope):
 cfg=S[scope];return [r for r in R if r['scope'] in cfg['scopes'] and r['id'] not in cfg.get('exclude',[])]
def allowed(scope):return set().union(*(variables(r['expression'])|{r['target']} for r in rules(scope)))
def alias_map(scope):
 words={};symbols={}
 for name in sorted(allowed(scope)):
  for a in Q[name]['aliases']:words.setdefault(norm(a),set()).add(name)
  symbols.setdefault(Q[name]['symbol'],set()).add(name)
 return words,symbols
def resolve(scope,s):
 words,symbols=alias_map(scope);v=symbols.get(s.strip()) or words.get(norm(s)) or set()
 return next(iter(v)) if len(v)==1 else None

def solve(scope,known,target):
 if scope not in S or target not in allowed(scope) or target in known or not known or set(known)-allowed(scope):return 'unsupported',None
 if len(known)>12 or any(not valid(n,v) for n,v in known.items()):return 'invalid_domain',None
 vals=dict(known); provenance={a:[] for a in known};used={a:{a} for a in known}
 for a,v in S[scope].get('constants',{}).items():
  v=F(v)
  if a in vals and vals[a]!=v:return 'conflict',None
  if a not in vals:vals[a]=v;provenance[a]=[{'constant':a,'value':str(v),'source':{'pdf_pages':[34],'block_ids':['b00114']}}];used[a]=set()
 try:
  for iteration in range(12):
   changed=False
   for r in rules(scope):
    expr=r['expression'];out=r['target'];inputs=variables(expr);all_vars=inputs|{out};missing=all_vars-vals.keys()
    if len(missing)>1:continue
    if not missing or missing=={out}:name=out;plan=expr
    else:
     if not r['invertible']:continue
     name=next(iter(missing));plan=isolate(expr,name,out)
    deps=variables(plan)
    if not deps<=vals.keys():continue
    try:v=evaluate(plan,vals)
    except Unresolved:
     # When all quantities are already given, an unevaluable relation cannot certify consistency.
     if not missing:return 'unresolved_relation',None
     continue
    except ZeroDivisionError:
     if not missing:return 'invalid_domain',None
     continue
    if not valid(name,v):return 'invalid_domain',None
    if name in vals:
     if vals[name]!=v:return 'conflict',None
     continue
    # Recheck inversion against the original relation, including sqrt branch and zero products.
    trial={**vals,name:v}
    if evaluate(expr,trial)!=trial[out]:return 'conflict',None
    vals[name]=v;used[name]=set().union(*(used[a] for a in deps));provenance[name]=[item for a in sorted(deps) for item in provenance[a]]+[{'record':r['id'],'source':r['source'],'target':name,'inputs':{a:str(vals[a]) for a in sorted(deps)},'value':str(v),'inverse':name!=out}];changed=True
   if not changed:break
  else:return 'budget',None
 except (Unresolved,ZeroDivisionError,ValueError,OverflowError):return 'unresolved_relation',None
 if scope in ('prop','dielectric','cd','ca') and vals.get('speed',F(0))>300000000:return 'invalid_domain',None
 if scope=='pad' and vals.get('payload',F(0))>1500:return 'invalid_domain',None
 if target not in vals:return 'incomplete',None
 if used[target]!=set(known):return 'unused_or_redundant_given',None
 return 'solved',{'value':vals[target],'derivation':provenance[target]}

SCOPE_ALIASES={norm(a):s for s,c in S.items() for a in c['aliases']}
# Carefully scoped Vietnamese sentence patterns. Every piece of the statement is consumed.
# No options or answer labels participate in routing or extraction.
NAT_NUM=r"(?:[0-9][0-9., ]{0,20}(?:\s*(?:[eE][+-]?\d{1,2}|\^\s*[+-]?\d{1,2}))?)"
NAT_BITS=NAT_NUM+r"\s*(?:bit|byte|octet)s?"
NAT_RATE=NAT_NUM+r"\s*(?:[kKmMgG]?(?:bit/s|bps))"
NAT_LENGTH=NAT_NUM+r"\s*(?:km|m|mm)"
NAT_SPEED=NAT_NUM+r"\s*(?:km/s|m/s)"
NAT_TIME=NAT_NUM+r"\s*(?:ns|μs|µs|us|ms|s|min|phút|h|giờ)"
# pattern, scope, target, ordered input fields (name, optional implicit unit)
NAT=[
 (rf"(?:trong|truyền)\s+({NAT_BITS})(?:\s+(?:được )?truyền(?: đi)?)?,\s*(?:có|phát hiện)\s+({NAT_BITS})\s+(?:bị lỗi|lỗi)[.;]\s*(?:tính|xác định|hỏi)\s+(?:tỷ|tỉ) lệ bit lỗi(?: là bao nhiêu)?\s*\?",'ber','ber',[('total_bits',''),('error_bits','')]),
 (rf"(?:trong|truyền)\s+({NAT_NUM})\s+bức điện(?:\s+(?:được )?truyền(?: đi)?)?,\s*có\s+({NAT_NUM})\s+bức điện\s+(?:bị )?lỗi không phát hiện được[.;]\s*(?:tính|xác định|hỏi)\s+(?:tỷ|tỉ) lệ lỗi còn lại(?: là bao nhiêu)?\s*\?",'residual','residual',[('total_frames',''),('error_frames','')]),
 (rf"(?:một )?(?:đường truyền|kênh truyền|mạng|hệ thống)(?:\s+có|\s+với)?\s+tốc độ (?:truyền bit|bit|truyền)\s+(?:là\s+|=\s*)?({NAT_RATE})[.;,]\s*(?:tính|xác định|hỏi)\s+(?:chu kỳ bit|thời gian bit)(?: là bao nhiêu)?\s*\?",'bit','period',[('rate','')]),
 (rf"(?:một )?(?:bức điện|khung)\s+(?:dài|có chiều dài)\s+({NAT_BITS})\s+(?:được )?truyền\s+(?:đi\s+)?với tốc độ\s+({NAT_RATE})[.;]\s*(?:tính|xác định|hỏi)\s+thời gian phát bức điện(?: là bao nhiêu)?\s*\?",'bit','serialization',[('bits',''),('rate','')]),
 (rf"(?:một )?(?:cáp|dây dẫn|đường truyền)\s+(?:dài|có chiều dài)\s+({NAT_LENGTH})[,;]\s*(?:vận tốc|tốc độ) lan truyền(?: tín hiệu)?\s+(?:là\s+|=\s*)?({NAT_SPEED})[.;]\s*(?:tính|xác định|hỏi)\s+thời gian lan truyền(?: tín hiệu)? một chiều(?: là bao nhiêu)?\s*\?",'prop','propagation',[('distance',''),('speed','')]),
 (rf"(?:một )?(?:cáp|dây dẫn|đường truyền)\s+(?:dài|có chiều dài)\s+({NAT_LENGTH})[,;]\s*(?:vận tốc|tốc độ) lan truyền(?: tín hiệu)?\s+(?:là\s+|=\s*)?({NAT_SPEED})[.;]\s*(?:tính|xác định|hỏi)\s+thời gian lan truyền khứ hồi(?: là bao nhiêu)?\s*\?",'prop','roundtrip',[('distance',''),('speed','')]),
 (rf"(?:một )?(?:mã|mã dữ liệu|phương pháp bảo toàn dữ liệu)\s+có khoảng cách hamming\s+(?:là\s+|=\s*)?({NAT_NUM})[.;]\s*(?:tính|xác định|hỏi)\s+số bit lỗi (?:tối đa )?chắc chắn phát hiện được(?: là bao nhiêu)?\s*\?",'hd','detect',[('hd','')]),
]
def parse_natural(s):
 for pat,scope,target,fields in NAT:
  # Preserve unit capitalization (MB/s must not silently become Mbit/s).
  m=re.fullmatch(pat,s,re.I)
  if m:
   known={name:quantity(value.strip()+(' '+unit if unit else ''),name) for (name,unit),value in zip(fields,m.groups())}
   return scope,known,target
 return None

def parse_question(q):
 from ai4industry.competition import strip_type_tag
 s=unicodedata.normalize('NFC',strip_type_tag(q['question'])).strip()
 s=re.sub(r'^\(chọn (?:1|một) đáp án\)\s*','',s,flags=re.I)
 if len(s)>650:return None
 # Scoped symbolic or natural language statements. No free-form substring guessing.
 m=re.fullmatch(r'(?:theo|áp dụng(?: công thức)?)\s+([^,;]+),\s*(.+?)[.;]\s*(?:hãy tính|tính|xác định)\s+(.+?)\s*\?',s,re.I)
 if not m:return parse_natural(s)
 scope=SCOPE_ALIASES.get(norm(m[1]));
 if not scope:return None
 target=resolve(scope,re.sub(r'\s+(?:là|bằng) bao nhiêu$','',m[3],flags=re.I).strip())
 if not target:return None
 known={}
 for clause in re.split(r';\s*|,\s+(?=[^\d])',m[2]):
  c=re.sub(r'^(?:cho|biết|với)\s+','',clause.strip(),flags=re.I)
  a=re.fullmatch(r'(.+?)\s*(?:=|\s+là\s+)\s*(.+)',c,flags=re.I)
  if not a:
   # Allow an exact natural-language quantity label followed by a number.
   a=re.fullmatch(r'(.+?)\s+([+-]?\d.+|[+-]?\d)',c)
  if not a:return None
  name=resolve(scope,a[1]);
  if name is None or name in known:return None
  known[name]=quantity(a[2],name)
 return scope,known,target

def stuffing_candidate(q):
 from ai4industry.competition import strip_type_tag
 s=norm(strip_type_tag(q['question']))
 m=re.fullmatch(r'(?:theo|áp dụng) phương pháp nhồi bit 0 sau (\d{1,2}) bit 1 liên tiếp, (?:dãy bit nguồn|dãy bit dữ liệu)\s*(?:=|là)\s*([01]{1,256})[.;]\s*(?:hãy tính|xác định|tính)\s*(dãy bit gửi đi|số bit 0 được chèn|số bit được chèn)\s*\?',s)
 if not m:return {'status':'unsupported'}
 n=int(m[1]);data=m[2]
 if not 2<=n<=32:return {'status':'unsupported'}
 run=0;out=[];inserted=0
 for bit in data:
  out.append(bit);run=run+1 if bit=='1' else 0
  if run==n:out.append('0');run=0;inserted+=1
 output=''.join(out);opts=q['options']
 if m[3]=='dãy bit gửi đi':
  if any(not re.fullmatch(r'[01]{1,512}',v.strip()) for v in opts.values()):return {'status':'unsupported'}
  matches=[a for a,v in opts.items() if v.strip()==output];value=output;dim='bitstring'
 else:
  if any(not re.fullmatch(r'\d{1,3}(?:\s*bit)?',norm(v)) for v in opts.values()):return {'status':'unsupported'}
  matches=[a for a,v in opts.items() if int(norm(v).split()[0])==inserted];value=str(inserted);dim='count'
 if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
 return {'status':'solved','answer':matches[0],'rule':'verified_v211_stuffing','value':value,'dimension':dim,'derivation':[{'record':'stuff_zero_after_n_ones','source':{'document':'Data-AI4I-Hackathon.pdf','document_sha256':R[0]['source']['document_sha256'],'pdf_pages':[90,91],'block_ids':['b00473','b00474'],'verification':'visual PDF check'},'target':'stuffed_bits','inputs':{'n':n,'data':data},'value':output}],'scope':'stuffing'}

def candidate(q):
 if q.get('description') or q.get('question_type')!='single_choice':return {'status':'unsupported'}
 try:
  task=parse_question(q)
  if not task:return stuffing_candidate(q)
  scope,known,target=task;status,result=solve(scope,known,target)
  if status!='solved':return {'status':status}
  options={a:quantity(v,target) for a,v in q['options'].items()}
  matches=[a for a,v in options.items() if v==result['value']]
  if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
  return {'status':'solved','answer':matches[0],'rule':'verified_v211_graph','value':str(result['value']),'dimension':Q[target]['dimension'],'derivation':result['derivation'],'scope':scope}
 except (Unresolved,ValueError,DecimalException,ZeroDivisionError,OverflowError):return {'status':'unsupported_quantity'}
