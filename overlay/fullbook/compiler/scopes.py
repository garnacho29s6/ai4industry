"""Conservative explicit scope selection; only independent excluded declarations.
No fuzzy removal of distractors, no option-based selection, all span offsets retained.
"""
import re
from functools import lru_cache
from .semantic import compile_semantic,fold,_alt,_phrase_rx,_value,ROLES,EXTRA_ROLES,JOIN
from .recognition import norm,slot
from .ir import Evidence,ReasoningIR

# Only declarations of a separate auxiliary object, not arbitrary sentence removal.
SUBJECT=_phrase_rx(r'(?:đối tượng|khung(?: MAC)?|tuyến(?: cáp)?|kênh(?: truyền)?|đoạn (?:RS-485|MBP)|bộ mã|khối|bản tin(?: ASCII| RTU)?)\s+(?:dự phòng|tham chiếu)(?:\s+riêng)?(?!\w)')
BEFORE=_phrase_rx(r'không (?:dùng|sử dụng|lấy) (?:số liệu|dữ kiện|thông số) của đối tượng (?:dự phòng|tham chiếu)\.')
AFTER=_phrase_rx(r'chỉ tính cho đối tượng đích, không (?:lấy|dùng|sử dụng) (?:dữ kiện|số liệu|thông số) (?:dự phòng|tham chiếu)\.')
TARGET=_phrase_rx(r'(?:một\s+)?(?:khung(?: MAC Ethernet| Ethernet MAC)?|tuyến(?: cáp)?|kênh(?: truyền)?|đoạn (?:RS-485|MBP)|bộ mã|khối dữ liệu|bản tin Modbus RTU)\s+(?:đích|đang xét)(?!\w)')
INTRO=_phrase_rx(r'(?:có|gồm|chứa|dùng|phát|gửi|với)\s+')
NOISE=_phrase_rx(r'(?:lý tưởng không nhiễu|lý tưởng không có nhiễu|có nhiễu|không nhiễu)(?!\w)')
@lru_cache(maxsize=1)
def patterns():
 # Reuse the quantity lexicon only to verify that excluded statement is a set of
 # independent declarations. It is never passed to the calculation backend.
 out=[]
 for role,(sem,aliases) in ROLES.items():
  a=_alt((*aliases,*EXTRA_ROLES.get(role,()))); v='(?P<value>'+_value(sem)+r')(?![\w/])'
  for p in [a+r'\s*(?:(?:=|:|(?i:là|la|bằng|bang))\s*)?'+v, v+r'\s+'+a]:out.append((role,sem,re.compile(p)))
 return out

def _unused(text):
 sub=SUBJECT.match(text)
 if not sub:return False
 pos=sub.end();pos+=len(text[pos:])-len(text[pos:].lstrip());n=0
 while pos<len(text):
  if n>12:return False
  m=INTRO.match(text,pos)
  if m:pos=m.end()
  m=NOISE.match(text,pos)
  if m:end=m.end()
  else:
   ends=[]
   for role,sem,p in patterns():
    m=p.match(text,pos)
    if not m or (m.end()<len(text) and not JOIN.match(text,m.end())):continue
    try:slot(text,role,sem,*m.span('value'));ends.append(m.end())
    except (ValueError,TypeError,KeyError):continue
   if not ends:return False
   end=max(ends);n+=1
  pos=end
  if pos==len(text):break
  m=JOIN.match(text,pos)
  if not m:return False
  pos=m.end()
 return n>0

def compile_scoped(raw):
 stem=norm(raw)
 if len(stem)>1500 or not SUBJECT.match(stem):return None
 # First complete sentence only; decimal points are never sentence boundaries.
 sep=re.search(r'\.\s+',stem)
 if not sep or not _unused(stem[:sep.start()]):return None
 a=sep.end();b=len(stem);proof=[]
 m=BEFORE.match(stem,a)
 if m:
  proof.append((a,m.end()));a=m.end();a+=len(stem[a:])-len(stem[a:].lstrip())
 else:
  # No leading exclusion: require an explicit target subject plus trailing instruction.
  m=AFTER.search(stem,a)
  if not m or m.end()!=len(stem) or not TARGET.match(stem,a):return None
  proof.append((m.start(),m.end()));b=m.start()
 b=len(stem[:b].rstrip())
 if a>=b:return None
 ir=compile_semantic(stem[a:b])
 if ir is None:return None
 # Preserve original canonical text and original scope span, never hide excluded data.
 sl=tuple(x.model_copy(update={'start':x.start+a,'end':x.end+a}) for x in ir.slots)
 ev=tuple(x.model_copy(update={'start':x.start+a,'end':x.end+a}) for x in ir.conditions)
 ev+=(Evidence(condition='excluded_auxiliary_scope',state='PASS',start=0,end=sep.start(),text=stem[:sep.start()]),)
 ev+=tuple(Evidence(condition='explicit_scope_selection',state='PASS',start=x,end=y,text=stem[x:y]) for x,y in proof)
 try:return ReasoningIR(stem=stem,formula_id=ir.formula_id,target=ir.target,entity=ir.entity,slots=sl,conditions=ev,route=ir.route)
 except ValueError:return None
