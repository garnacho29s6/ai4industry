"""Additional source-derived natural grammar for the verified v211 graph.
No gold, benchmark IDs, approximate option matching or implicit physical constants.
"""
import re,unicodedata
from fractions import Fraction
from decimal import DecimalException
import calc_v211 as g
# Each pattern consumes a full problem. Named captures are canonical quantities.
# Keep original spelling for units, in particular MB/s != Mb/s.
N=g.NUM+r"(?:\s*(?:[eE][+-]?\d{1,2}|\^\s*[+-]?\d{1,2}))?"; RATE=g.NAT_RATE; TIME=g.NAT_TIME; BITS=g.NAT_BITS; LENGTH=g.NAT_LENGTH; SPEED=g.NAT_SPEED
FREQ=N+r'\s*(?:[kKmMgG]?Hz)'
SEP=r'\s*(?:[,;.]|\bvà\b)\s*'
ASK=r'\s*(?:[.;,]\s*)?(?:(?:hãy\s+)?tính|xác định|hỏi)\s+'
END=r'(?:\s+(?:là|bằng) bao nhiêu)?\s*\?'
def cap(n,p):return f'(?P<{n}>{p})'
PATS=[]
def add(scope,target,stem,ask):PATS.append((scope,target,re.compile(stem+ASK+ask+END,re.I)))
add('bit','period',r'(?:cho\s+)?(?:tốc độ (?:truyền bit|bit|truyền)(?:\s+của (?:mạng|đường truyền))?\s*(?:là|=)?\s*|(?:một )?(?:mạng|đường truyền|kênh truyền)\s+(?:truyền|hoạt động)\s+(?:với|ở)\s+tốc độ\s+)'+cap('rate',RATE),r'(?:chu kỳ bit|thời gian (?:của một|một) bit)')
add('bit','rate',r'(?:cho\s+)?(?:chu kỳ bit|thời gian bit)\s*(?:là|=)?\s*'+cap('period',TIME),r'tốc độ (?:bit|truyền bit|truyền)')
add('bit','rate',r'(?:cho\s+)?tần số nhịp\s*(?:là|=)?\s*'+cap('clock',FREQ)+SEP+r'(?:mỗi nhịp truyền|số bit mỗi nhịp\s*(?:là|=)?)\s*'+cap('per_tick',N+r'\s*bit(?:/nhịp)?'),r'tốc độ (?:bit|truyền bit|truyền)')
add('bit','serialization',r'(?:cho\s+)?(?:một\s+)?(?:khung|bức điện)\s+(?:dài|gồm|có chiều dài)\s+'+cap('bits',BITS)+r'\s+(?:được\s+)?truyền\s+(?:đi\s+)?(?:ở|với)\s+tốc độ\s+'+cap('rate',RATE),r'thời gian (?:phát|truyền)(?: hết| toàn bộ)? (?:khung|bức điện)')
add('bit','bits',r'(?:cho\s+)?(?:thời gian (?:phát|truyền) bức điện)\s*(?:là|=)?\s*'+cap('serialization',TIME)+SEP+r'tốc độ (?:bit|truyền bit|truyền)\s*(?:là|=)?\s*'+cap('rate',RATE),r'(?:số bit|chiều dài) (?:của )?bức điện')
for target,ask in [('propagation',r'thời gian lan truyền(?: tín hiệu)? một chiều'),('roundtrip',r'thời gian lan truyền(?: tín hiệu)? (?:khứ hồi|hai chiều)')]:
 add('prop',target,r'(?:cho\s+)?(?:một\s+)?(?:cáp|dây dẫn|đường truyền)\s+(?:dài|có chiều dài)\s+'+cap('distance',LENGTH)+SEP+r'(?:tín hiệu lan truyền với vận tốc|vận tốc lan truyền(?: tín hiệu)?\s*(?:là|=)?)\s*'+cap('speed',SPEED),ask)
add('prop','distance',r'(?:cho\s+)?thời gian lan truyền(?: tín hiệu)? một chiều\s*(?:là|=)?\s*'+cap('propagation',TIME)+SEP+r'vận tốc lan truyền(?: tín hiệu)?\s*(?:là|=)?\s*'+cap('speed',SPEED),r'(?:chiều dài cáp|khoảng cách truyền|chiều dài đường truyền)')
add('prop','prop_ratio',r'(?:cho\s+)?thời gian lan truyền(?: tín hiệu)? một chiều\s*(?:là|=)?\s*'+cap('propagation',TIME)+SEP+r'chu kỳ bit\s*(?:là|=)?\s*'+cap('period',TIME),r'(?:tỷ|tỉ) số thời gian lan truyền (?:trên|và) chu kỳ bit')
add('ber','ber',r'(?:đã\s+)?truyền\s+'+cap('total_bits',BITS)+SEP+r'(?:trong đó\s+)?(?:có\s+)?'+cap('error_bits',BITS)+r'\s+(?:bị lỗi|lỗi)',r'(?:tỷ|tỉ) lệ bit lỗi')
add('ber','error_bits',r'(?:cho\s+)?(?:tỷ|tỉ) lệ bit lỗi\s*(?:là|=)?\s*'+cap('ber',N+r'\s*%?')+SEP+r'tổng số bit(?: được truyền(?: đi)?)?\s*(?:là|=)?\s*'+cap('total_bits',BITS),r'số bit (?:bị )?lỗi')
add('residual','residual',r'(?:đã\s+)?truyền\s+'+cap('total_frames',N)+r'\s+bức điện'+SEP+r'(?:trong đó\s+)?(?:có\s+)?'+cap('error_frames',N)+r'\s+bức điện\s+(?:bị )?lỗi không phát hiện được',r'(?:tỷ|tỉ) lệ lỗi còn lại')
add('hd','detect',r'(?:cho\s+)?(?:mã\s+có\s+)?khoảng cách hamming\s*(?:là|=)?\s*'+cap('hd',N),r'số bit lỗi (?:tối đa )?chắc chắn phát hiện được')
add('pad','padding',r'(?:cho\s+)?(?:một\s+)?khung ethernet không vlan\s+có\s+(?:ô dữ liệu dài|dữ liệu dài|chiều dài dữ liệu là)\s*'+cap('payload',N+r'\s*bytes?'),r'số byte (?:đệm|pad|padding)(?: cần thêm)?')

def candidate(q):
 if q.get('description') or q.get('question_type')!='single_choice':return {'status':'unsupported'}
 from ai4industry.competition import strip_type_tag
 s=unicodedata.normalize('NFC',strip_type_tag(q['question'])).strip()
 # Require full grammar and unique scoped interpretation. All givens are used by graph.
 if len(s)>650:return {'status':'unsupported'}
 try:
  hits=[]
  for scope,target,p in PATS:
   m=p.fullmatch(s)
   if not m:continue
   known={n:g.quantity(v.strip(),n) for n,v in m.groupdict().items()}
   hits.append((scope,target,known))
  if not hits:return {'status':'unsupported'}
  scope,target,known=hits[0]
  if any(h!=hits[0] for h in hits):return {'status':'ambiguous_scope'}
  status,result=g.solve(scope,known,target)
  if status!='solved':return {'status':status}
  values={a:g.quantity(v,target) for a,v in q['options'].items()}
  matches=[a for a,v in values.items() if v==result['value']]
  if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
  return {'status':'solved','answer':matches[0],'rule':'verified_v212_natural','scope':scope,'value':str(result['value']),'dimension':g.Q[target]['dimension'],'derivation':result['derivation']}
 except (g.Unresolved,ValueError,DecimalException,ZeroDivisionError,OverflowError):return {'status':'unsupported_quantity'}
