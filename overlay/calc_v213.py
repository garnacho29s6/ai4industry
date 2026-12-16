"""Additional strict, source-verified natural-language grammar for existing graph.
No new source facts; exact option matching, no defaults except verified graph constants.
"""
import re,unicodedata
from decimal import DecimalException
import calc_v211 as g
from calc_v212 import N,RATE,TIME,BITS,LENGTH,SPEED,FREQ,SEP,ASK,END,cap
PATS=[]
def add(scope,target,stem,ask):PATS.append((scope,target,re.compile(stem+ASK+ask+END,re.I)))
# Full match only: do not consume conditions or unrecognized givens.
add('bit','period',r'(?:một )?(?:mạng|đường truyền|kênh truyền)\s+(?:có|với)\s+tốc độ\s+(?:truyền bit|bit|truyền)?\s*(?:là\s+)?'+cap('rate',RATE),r'(?:chu kỳ bit|thời gian bit|thời gian một bit)')
add('bit','serialization',r'(?:cho\s+)?(?:tốc độ (?:bit|truyền bit|truyền))\s*(?:là|=)?\s*'+cap('rate',RATE)+SEP+r'(?:khung|bức điện)\s+(?:dài|gồm|có chiều dài)\s+'+cap('bits',BITS),r'thời gian (?:phát|truyền)(?: hết| toàn bộ)? (?:khung|bức điện)')
add('bit','clock',r'(?:cho\s+)?tốc độ (?:bit|truyền bit|truyền)\s*(?:là|=)?\s*'+cap('rate',RATE)+SEP+r'(?:mỗi nhịp truyền|số bit mỗi nhịp\s*(?:là|=)?)\s*'+cap('per_tick',N+r'\s*bit(?:/nhịp)?'),r'tần số nhịp')
add('prop','speed',r'(?:cho\s+)?(?:cáp|đường truyền)\s+(?:dài|có chiều dài)\s+'+cap('distance',LENGTH)+SEP+r'thời gian lan truyền(?: tín hiệu)? một chiều\s*(?:là|=)?\s*'+cap('propagation',TIME),r'vận tốc lan truyền(?: tín hiệu)?')
add('prop','prop_ratio',r'(?:cho\s+)?(?:cáp|đường truyền)\s+(?:dài|có chiều dài)\s+'+cap('distance',LENGTH)+SEP+r'vận tốc lan truyền(?: tín hiệu)?\s*(?:là|=)?\s*'+cap('speed',SPEED)+SEP+r'tốc độ (?:bit|truyền bit|truyền)\s*(?:là|=)?\s*'+cap('rate',RATE),r'(?:tỷ|tỉ) số thời gian lan truyền (?:trên|và) chu kỳ bit')
add('dielectric','factor',r'(?:cho\s+)?(?:môi trường|điện môi) không từ tính\s+có hằng số điện môi\s*(?:là|=)?\s*'+cap('epsilon',N),r'hệ số vận tốc')
add('dielectric','epsilon',r'(?:cho\s+)?(?:môi trường|điện môi) không từ tính\s+có hệ số vận tốc\s*(?:là|=)?\s*'+cap('factor',N),r'hằng số điện môi')
add('asi','cycle',r'(?:cho\s+)?bus AS-i\s+gửi\s+'+cap('base_frames',N)+r'\s+(?:bức điện|khung)\s+(?:ban đầu|theo chu kỳ)'+SEP+r'gửi lại\s+'+cap('retries',N)+r'\s+(?:bức điện|khung)'+SEP+r'mỗi (?:bức điện|khung)\s+(?:dài|gồm)\s+'+cap('frame_bits',BITS)+SEP+r'chu kỳ bit\s*(?:là|=)?\s*'+cap('period',TIME),r'(?:thời gian|chu kỳ) (?:của )?bus AS-i')
add('mtbf','mtbf',r'(?:cho\s+)?(?:đường truyền|mạng) truyền liên tục\s+với tốc độ\s+'+cap('rate',RATE)+SEP+r'mỗi bức điện\s+(?:dài|gồm)\s+'+cap('frame_bits',BITS)+SEP+r'(?:tỷ|tỉ) lệ lỗi còn lại\s*(?:là|=)?\s*'+cap('residual',N+r'\s*%?'),r'(?:MTBF|thời gian trung bình giữa hai lần lỗi)')
def candidate(q):
 if q.get('description') or q.get('question_type')!='single_choice':return {'status':'unsupported'}
 from ai4industry.competition import strip_type_tag
 s=unicodedata.normalize('NFC',strip_type_tag(q['question'])).strip()
 if len(s)>650:return {'status':'unsupported'}
 try:
  hits=[]
  for scope,target,p in PATS:
   m=p.fullmatch(s)
   if m:hits.append((scope,target,{n:g.quantity(v.strip(),n) for n,v in m.groupdict().items()}))
  if not hits:return {'status':'unsupported'}
  scope,target,known=hits[0]
  if any(h!=hits[0] for h in hits):return {'status':'ambiguous_scope'}
  status,r=g.solve(scope,known,target)
  if status!='solved':return {'status':status}
  opts={a:g.quantity(v,target) for a,v in q['options'].items()};matches=[a for a,v in opts.items() if v==r['value']]
  if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
  return {'status':'solved','answer':matches[0],'rule':'verified_v213_natural','scope':scope,'value':str(r['value']),'dimension':g.Q[target]['dimension'],'derivation':r['derivation']}
 except (g.Unresolved,ValueError,DecimalException,ZeroDivisionError,OverflowError):return {'status':'unsupported_quantity'}
