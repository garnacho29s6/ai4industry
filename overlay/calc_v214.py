'''Exact scope-based numerical and symbolic formula queries. No LLM and no benchmark keys.'''
import re,unicodedata
from fractions import Fraction as F
from decimal import DecimalException
import calc_v211 as g
from calc_v212 import N,RATE,TIME,BITS,SEP,ASK,END,cap
from knowledge_v214 import clean_stem
from ai4industry import policy
PATS=[]
def add(scope,target,pattern):PATS.append((scope,target,re.compile(pattern,re.I)))
add('bit','period',r'(?:một )?(?:mạng|đường truyền|kênh truyền|hệ thống) (?:có |sử dụng )?tốc độ (?:truyền bit |bit |truyền )?(?:là )?'+cap('rate',RATE)+r'[,.;]?\s*(?:thì )?(?:chu kỳ bit|thời gian bit|thời gian truyền một bit) (?:là|bằng) bao nhiêu\s*\?')
add('bit','rate',r'(?:một )?(?:mạng|đường truyền|kênh truyền) (?:có )?(?:chu kỳ bit|thời gian bit) (?:là )?'+cap('period',TIME)+r'[,.;]?\s*(?:thì )?tốc độ (?:truyền bit|bit|truyền) (?:là|bằng) bao nhiêu\s*\?')
add('hd','detect',r'(?:một )?(?:mã|mã dữ liệu|phương pháp bảo toàn dữ liệu) có (?:khoảng cách hamming|HD) (?:bằng |là | = )?'+cap('hd',N)+r'[,.;]?\s*(?:thì )?(?:phát hiện chắc chắn tối đa bao nhiêu bit lỗi|chắc chắn phát hiện được tối đa bao nhiêu bit lỗi)\s*\?')
add('bit','serialization',r'(?:một )?(?:khung|bức điện) (?:dài|gồm) '+cap('bits',BITS)+r' (?:được )?truyền (?:ở|với) tốc độ '+cap('rate',RATE)+r'[,.;]?\s*(?:thì )?thời gian (?:phát|truyền)(?: hết)? (?:khung|bức điện) (?:là|bằng) bao nhiêu\s*\?')
add('bit','period',r'(?:một )?(?:mạng|đường truyền|kênh truyền)(?: số)? (?:hoạt động|truyền) (?:ở|với) tốc độ '+cap('rate',RATE)+r'[.;,]\s*(?:theo định nghĩa (?:thời gian bit|chu kỳ bit),\s*)?(?:mỗi bit kéo dài bao lâu|thời gian bit là bao nhiêu|chu kỳ bit là bao nhiêu)\s*\?')
# Symbolic retrieval: explicit statement of meanings, no assumption about overloaded symbols.
FORMULAS=[('bit_period',r'(?:biết |cho )?v là tốc độ bit[,;.]\s*(?:công thức (?:tính )?(?:chu kỳ bit|thời gian bit)(?: t_b)? (?:là|là gì|nào)|(?:chu kỳ bit|thời gian bit)(?: t_b)? được tính (?:như thế nào|theo công thức nào))\s*\?',{'1/v','v^(-1)','v^-1','v**(-1)','v**-1'},'b00109',33,{'v','1/v','v^(-1)','v^-1','v**(-1)','v**-1','2*v','v/2','2/v','1/(2*v)','v^2','v**2','1/v^2','1/v**2'}),('clock_rate',r'(?:biết |cho )?f là tần số nhịp[,;]\s*n là số bit (?:truyền đi )?mỗi nhịp[,;.]\s*công thức (?:tính )?tốc độ bit (?:v )?(?:là|là gì|nào)\s*\?',{'f*n','n*f'},'b00105',33,{'f*n','n*f','f/n','n/f','f+n','n+f','f-n','n-f','1/(f*n)','1/(n*f)'})]
# Additional direction: ask for the period expressed as a function of a named bit-rate variable.
FORMULAS.append(('bit_period',r'(?:thời gian bit|chu kỳ bit)(?: \((?:hay )?(?:chu kỳ bit|thời gian bit)(?: t_?b)?\))?(?: t_?b)? (?:được )?(?:xác định|tính|biểu diễn) (?:như thế nào|theo công thức nào) theo tốc độ bit v\s*\?',{'1/v','v^(-1)','v^-1','v**(-1)','v**-1'},'b00109',33,FORMULAS[0][-1]|{'√v','sqrt(v)'}))
def expr(s,target):
 s=re.sub(r'\s+','',unicodedata.normalize('NFC',s)).replace('×','*').replace('·','*').replace('−','-').replace('²','^2').replace('$','')
 # Only allow the expected left hand side; case-sensitive symbols.
 if '=' in s:
  lhs,s=s.split('=',1)
  if lhs not in ({'T_B','TB','Tᵦ'} if target=='bit_period' else {'v'}):return None
 return s
RULES=[(r'(?:sau|qua) (\d{1,2}) lần xung đột liên tiếp (?:trong|của) ethernet csma/cd[,.;]?\s*(?:theo thuật toán (?:beb|binary exponential backoff)[,.;]?\s*)?số khe thời gian chờ tối đa (?:là|bằng) bao nhiêu\s*\?',lambda n:2**min(n,10)-1 if 1<=n<16 else None,'b01471',245,'khe'),(r'(?:mạng as-i cơ bản|mạng as-i theo giáo trình) có (\d{1,2}) trạm tớ[,.;]?\s*(?:mỗi trạm tớ (?:ghép nối|kết nối) tối đa 4 thiết bị[,.;]?\s*)?số thiết bị tối đa (?:là|bằng) bao nhiêu\s*\?',lambda n:4*n if 1<=n<=31 else None,'b01319',221,'thiết bị')]
def candidate(q):
 if q.get('description') or q['question_type']!='single_choice' or set(q['options'])!=set('ABCD') or policy.needs_vision(q):return {'status':'unsupported'}
 s=unicodedata.normalize('NFC',clean_stem(q['question'])).strip()
 if len(s)>650:return {'status':'unsupported'}
 try:
  for name,p,valid,b,page,domain in FORMULAS:
   if not re.fullmatch(p,s,re.I):continue
   vals={a:expr(x,name) for a,x in q['options'].items()};hits=[a for a,v in vals.items() if v in valid]
   if len(hits)!=1 or any(v not in domain for v in vals.values()) or len(set(vals.values()))!=4:return {'status':'ambiguous_or_unmatched'}
   return dict(status='solved',answer=hits[0],rule='verified_v214_formula',derivation=[{'target':name,'source':{'block_id':b,'pdf_pages':[page]}}])
  for p,fn,b,page,unit in RULES:
   m=re.fullmatch(p,s,re.I)
   if not m:continue
   n=fn(int(m[1]))
   if n is None:return {'status':'invalid_domain'}
   from knowledge_v214 import number
   vals={a:number(v,unit) for a,v in q['options'].items()};hits=[a for a,v in vals.items() if v==n]
   if len(hits)!=1 or len(set(vals.values()))!=4:return {'status':'ambiguous_or_unmatched'}
   return dict(status='solved',answer=hits[0],rule='verified_v214_rule',value=str(n),derivation=[{'target':'count','source':{'block_id':b,'pdf_pages':[page]}}])
  hits=[]
  for scope,target,p in PATS:
   m=p.fullmatch(s)
   if m:hits.append((scope,target,{n:g.quantity(v.strip(),n) for n,v in m.groupdict().items()}))
  if not hits:return {'status':'unsupported'}
  if any(x!=hits[0] for x in hits):return {'status':'ambiguous_scope'}
  scope,target,known=hits[0];status,r=g.solve(scope,known,target)
  if status!='solved':return {'status':status}
  vals={a:g.quantity(v,target) for a,v in q['options'].items()};matches=[a for a,v in vals.items() if v==r['value']]
  if len(matches)!=1 or len(set(vals.values()))!=4:return {'status':'ambiguous_or_unmatched'}
  return dict(status='solved',answer=matches[0],rule='verified_v214_natural',scope=scope,value=str(r['value']),derivation=r['derivation'])
 except (g.Unresolved,ValueError,DecimalException,ZeroDivisionError,OverflowError):return {'status':'unsupported_quantity'}
