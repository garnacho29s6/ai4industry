"""DEV2.6.3: bounded Vietnamese relation compiler, not an unrestricted NLI model.
Reviewed source passages are hashed; no question IDs, gold, or answer positions.
Reader spans prioritize evidence only, never manufacture truth or hide conflicts.
"""
import hashlib,json,math,os,re,time,unicodedata
from functools import lru_cache
from dataclasses import dataclass
from .units import parse
from .constraints import State,compare,negate
from .matching import verify_options
from ..bridge import blocks

# Scan checked against PDF pages (1-based). Only selected complete sentences
# are approved; other OCR sentences in the same block remain untrusted.
REVIEWED={
 'b00575':('77f26f0f7cd1e44c4e0cd3986d5c7dc3ea088d1e298c606a479920ffc4cee913',(105,),-1,(0,1,2,3)),
 'b01224':('7292c14a0a8f89c6cc111d47f047bb0ad26ce5735f4802cf676e96eb09911e87',(205,206),-1,(0,1,2,3)),
 'b01319':('3d8c108c34d10255b9a990129a7ec8043af0078939822d16173f40c18199aacf',(221,),-2,(0,4)),
}

def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip().rstrip('.').strip()
def low(s):return norm(s).casefold()
def sentences(text):
 # Decimal points are not sentence boundaries.
 return [(m.start(),m.end(),m.group()) for m in re.finditer(r'\S.*?(?:[.!?](?=\s|$)|$)',text,re.S)]

def section(s):return re.sub(r'^\d+(?:\.\d+)*\s+','',s).strip()
@dataclass(frozen=True)
class Atom:
 key:str; relation:str; value:object; condition:str=''; neg:bool=False

# Closed grammar over technical relation names, not protocol-specific values.
PROPS={
 'điện áp chênh lệch ở đầu thu':('receiver_diff','voltage'),
 'điện áp chênh lệch ở đầu vào bên nhận':('receiver_diff','voltage'),
 'chiều dài cáp dẫn':('cable_length','distance'),
 'chiều dài tổng cộng của cáp truyền':('total_cable_length','distance'),
 'tốc độ truyền':('rate','bit_rate'),
 'tốc độ truyền dẫn':('rate','bit_rate'),
 'thời gian bit':('bit_time','time'),
}
OPS={'là':'eq','bằng':'eq','tối thiểu':'min','ít nhất':'ge','tối đa':'max','nhiều nhất':'le','lớn hơn':'gt','nhỏ hơn':'lt','không bằng':'ne','tối thiểu là':'min','tối đa là':'max','không lớn hơn':'le','không nhỏ hơn':'ge'}
FEATURES={'điện áp chênh lệch đối xứng':'differential_symmetric','tín hiệu điện áp chênh lệch đối xứng':'differential_symmetric','đôi dây xoắn':'twisted_pair'}

def quantity(s,dim):
 # Only spelling normalization, never case-fold SI prefixes (mV/MV differ).
 s=re.sub(r'(?<=\d)\s*mét$', ' m',s.strip(),flags=re.I)
 v,_=parse(s,dim)
 if v<0:raise ValueError('nonnegative property required')
 return v

def match(pattern,s):return re.fullmatch(pattern,s,re.I)
def strip_entity(s,entity):
 m=re.match(re.escape(entity)+r'\s+',s,re.I)
 return s[m.end():] if m else s

def numeric(key,rel,s,dim,cond=''):
 try:return Atom(key,rel,quantity(s,dim),cond)
 except (ValueError,ArithmeticError,KeyError):return None

def compile_claim(text,entity):
 s=strip_entity(norm(text),entity)
 # Full consumption: no unparsed qualification, compound or exception.
 m=match(r'(không )?(?:dùng|sử dụng) (.+)',s)
 if m and low(m[2]) in FEATURES:return Atom('feature:'+FEATURES[low(m[2])],'eq',True,neg=bool(m[1]))
 m=match(r'(?:điện áp chênh lệch) (dương|âm) (?:tương ứng|ứng với)(?: trạng thái)? logic ([01])',s)
 if m:return Atom('voltage_sign:'+low(m[1]),'eq',int(m[2]))
 m=match(r'có thể truyền (?:đến|tới) (.+?) (?:mà )?không cần bộ lặp',s)
 if m:return numeric('distance_reach','witness',m[1],'distance','no_repeater')
 # An explicit exact rated maximum/minimum is distinct from a mere bound.
 for prop,(key,dim) in PROPS.items():
  for op in sorted(OPS,key=len,reverse=True):
   m=match(re.escape(prop)+r' '+re.escape(op)+r' (.+?)( không cần bộ lặp)?',s)
   if m:
    cond='no_repeater' if m[2] else ''
    if cond and key not in ('cable_length','total_cable_length'):return None
    return numeric(key,OPS[op],m[1],dim,cond)
  m=match(re.escape(prop)+r' (?:nằm trong khoảng|từ) (.+?) (?:đến|tới) (.+)',s)
  if m:
   try:
    a,b=quantity(m[1],dim),quantity(m[2],dim)
    if a<=b:return Atom(key,'range',(a,b))
   except (ValueError,ArithmeticError,KeyError):pass
 return None

def compile_source(text,entity):
 s=norm(text);out=[]
 # The explicit comparison clause must name the current section, not the other entity.
 m=match(r'Khác với [^,]+, '+re.escape(entity)+r' sử dụng tín hiệu điện áp chênh lệch đối xứng giữa hai dây dẫn A và B, nhờ vậy giảm được nhiễu và cho phép tăng chiều dài dây dẫn một cách đáng kể',s)
 if m:return [Atom('feature:differential_symmetric','eq',True)]
 s=strip_entity(s,entity)
 m=match(r'thích hợp cho phạm vi truyền dẫn tới (.+?) mà không cần bộ lặp',s)
 if m:out=[numeric('distance_reach','witness',m[1],'distance','no_repeater')]
 m=match(r'điện áp chênh lệch (dương|âm) ứng với trạng thái logic ([01]) và (dương|âm) ứng với trạng thái logic ([01])',s)
 if m and low(m[1])!=low(m[3]) and m[2]!=m[4]:return [Atom('voltage_sign:'+low(m[1]),'eq',int(m[2])),Atom('voltage_sign:'+low(m[3]),'eq',int(m[4]))]
 m=match(r'điện áp chênh lệch ở đầu vào bên nhận có thể xuống tới (.+)',s)
 if m:out=[numeric('receiver_diff','witness',m[1],'voltage')]
 if match(r'sử dụng đôi dây xoắn là môi trường truyền',s):return [Atom('feature:twisted_pair','eq',True)]
 m=match(r'chiều dài cáp dẫn tối đa là (.+?) không cần bộ lặp',s)
 if m:out=[numeric('cable_length','exact_max',m[1],'distance','no_repeater')]
 m=match(r'chiều dài tổng cộng của cáp truyền cho phép tối đa là (.+)',s)
 if m:out=[numeric('total_cable_length','exact_max',m[1],'distance')]
 # No inference from the qualified RS-485 rate sentence, unless condition is modeled.
 m=match(r'tốc độ truyền được quy định là (.+?), tương đương với thời gian bit là (.+)',s)
 if m:out=[numeric('rate','eq',m[1],'bit_rate'),numeric('bit_time','eq',m[2],'time')]
 return [x for x in out if x is not None]

def relation(f,q):
 if f.key!=q.key or f.condition!=q.condition:return State.UNKNOWN
 r=State.UNKNOWN
 if f.relation=='eq' and q.relation in ('eq','ne','ge','gt','le','lt'):
  r=compare(f.value,q.relation,q.value)
 elif f.relation=='exact_max' and q.relation in ('max','le'):r=compare(f.value,'eq' if q.relation=='max' else 'le',q.value)
 elif f.relation=='exact_min' and q.relation in ('min','ge'):r=compare(f.value,'eq' if q.relation=='min' else 'ge',q.value)
 elif f.relation=='witness':
  # A witnessed feasible value refutes a universal bound that excludes it.
  # It never proves a precise extremum or a different feasible value.
  if q.relation=='witness' and f.value==q.value:r=State.PASS
  elif q.relation in ('min','max','ge','gt','le','lt') and compare(f.value,{'min':'ge','max':'le'}.get(q.relation,q.relation),q.value)==State.FAIL:r=State.FAIL
 elif f.relation=='range' and q.relation=='range':
  a,b=f.value;c,d=q.value
  if c<=a and b<=d:r=State.PASS
  elif a<c or b>d:r=State.FAIL
 return negate(r) if q.neg else r

@lru_cache(maxsize=1)
def reviewed_index():
 out={}
 from .text_reasoning import issue_pages
 for bid,(sha,pages,scope_i,indices) in REVIEWED.items():
  b=blocks().get(bid,{})
  text=b.get('text','');path=tuple(b.get('heading_path',()))
  if hashlib.sha256(text.encode()).hexdigest()!=sha or tuple(b.get('pdf_pages',()))!=pages or set(pages)&set(issue_pages()) or b.get('blocked') or b.get('source_issue') or len(path)<abs(scope_i):continue
  entity=section(path[scope_i]);ss=sentences(text)
  for i in indices:
   if i>=len(ss):continue
   a,e,s=ss[i]
   for atom in compile_source(s,entity):out.setdefault(entity.casefold(),[]).append((bid,a,e,s,atom,pages))
 return out

STEM=re.compile(r'(?:theo giáo trình,? )?(?:những |các )?(?:nhận định|phát biểu|mệnh đề) nào (?:sau đây )?(đúng|sai|không đúng) về (.+?)\?',re.I)
def intent(stem):
 m=STEM.fullmatch(norm(stem))
 if not m:return None
 entity=norm(m[2]);return (entity,m[1].casefold()!='đúng') if entity.casefold() in reviewed_index() else None

def hint_valid(h,bid,a,e,text):
 # A reader-selected span must include the complete source sentence, not just the number.
 if not isinstance(h,dict) or h.get('source')!=bid:return False
 x,y=h.get('start'),h.get('end')
 if type(x)is not int or type(y)is not int or not 0<=x<=a<e<=y<=len(text):return False
 return text[x:y]==h.get('text') and isinstance(h.get('null_margin'),(float,int)) and math.isfinite(h['null_margin']) and h['null_margin']>0

def audit(raw,binding,hints=None,budget_ms=80):
 from sample_parser import split_sample
 start=time.perf_counter();out={'status':'abstain','candidate':None,'checks':{},'automatic_answer_allowed':False,'reader_supported_labels':[],'reader_complete':False,'scope':'scan_reviewed_bounded_claims'}
 try:
  item=split_sample(raw)
  if not item:return out
  (_,kind),stem,opts=item;target=intent(stem)
  if not target or kind not in ('single_choice','multi_answer') or not 2<=len(opts)<=6 or len(set(map(low,opts.values())))!=len(opts):return out
  entity,negative=target;facts=reviewed_index()[entity.casefold()]
  for label,claim in opts.items():
   if len(claim)>300:continue
   q=compile_claim(claim,entity)
   if not q:continue
   proofs=[]
   for bid,a,e,s,f,pages in facts:
    if bid not in binding.get('matched_blocks',()):continue
    st=relation(f,q)
    if st==State.UNKNOWN:continue
    text=blocks()[bid]['text'];reader=any(hint_valid(h,bid,a,e,text) for h in (hints or {}).get(label,[]))
    proofs.append({'source':bid,'pdf_pages':pages,'start':a,'end':e,'evidence':s,'state':st.value,'key':q.key,'source_relation':f.relation,'claim_relation':q.relation,'source_value':str(f.value),'claim_value':str(q.value),'condition':q.condition,'reader_supported':reader})
   if proofs and len({x['state'] for x in proofs})==1:
    out['checks'][label]={'state':proofs[0]['state'],'proofs':proofs}
    if any(p['reader_supported'] for p in proofs):out['reader_supported_labels'].append(label)
   if (time.perf_counter()-start)*1000>budget_ms:out['reason']='budget';return out
  if out['checks']:out['status']='scored'
  if set(out['checks'])==set(opts):
   states={k:State(v['state']) for k,v in out['checks'].items()};states={k:negate(v) if negative else v for k,v in states.items()}
   out['candidate']=verify_options(states,kind);out['reader_complete']=set(out['reader_supported_labels'])==set(opts)
   if out['candidate'] is not None:out['status']='candidate'
  if (time.perf_counter()-start)*1000>budget_ms:out.update(candidate=None,status='abstain',reason='budget')
 except Exception as exc:out['reason']=type(exc).__name__+': '+str(exc)[:150]
 finally:out['latency_ms']=round((time.perf_counter()-start)*1000,3)
 return out

def native_candidate(q,binding):
 # Opt-in only after earlier solvers decline. Explicit parser identity and no
 # visual/description input. No reader model required to prove reviewed facts.
 if os.getenv('AI4I_V226_SEMANTIC_CLAIM','off')!='guard':return {'status':'unsupported'}
 from sample_parser import _scope
 from canonical_v2253 import strip_metadata
 item=_scope.get()
 if not item or q.get('description') or item[0][1]!=q.get('question_type') or item[2]!=q.get('options') or norm(strip_metadata(q['question'],q['question_type']))!=norm(item[1]):return {'status':'unsupported'}
 kind=item[0][1];header={'single_choice':'Chọn 1 đáp án','multi_answer':'Chọn nhiều đáp án'}.get(kind)
 if not header:return {'status':'unsupported'}
 raw='Câu 1. ('+header+')\n'+item[1]+'\n'+'\n'.join(k+'. '+v for k,v in item[2].items())
 r=audit(raw,binding)
 if r['candidate'] is None:return {'status':'unsupported'}
 ans=r['candidate'];print('V226_SEMANTIC_CLAIM_GUARD',json.dumps(r,ensure_ascii=False),flush=True)
 return {'status':'solved','answer':','.join(ans) if isinstance(ans,list) else ans,'rule':'v226_semantic_claim','derivation':[r],'latency_ms':r['latency_ms']}
