"""v2.10 experimental overlay. FTReady and v2.9 remain byte-identical."""
import os,sys,time,runpy,hashlib,json,re,inspect,types
from pathlib import Path
import v29_overlay as v29
import calc_v210
MODES={
 'v29_combined':set(),
 'v210_knowledge':{'knowledge'},
 'v210_budget':{'budget'},
 'v210_direct':{'direct','direct_wide','early'},
 'v210_speed':{'budget','direct','direct_wide','early','consistency'},
 'v210_vision':{'vision'},
 'v210_rag':{'rag'},
 'v210_balanced':{'knowledge','budget','direct','early','consistency'},
 'v210_all':{'knowledge','budget','direct','early','consistency','vision','rag'},
}
FILES=('v210_overlay.py','calc_v210.py','verified_formulas.json','symbol_registry.json','verified_facts.json')
def direct_eligible(q,route,visual=False,wide=False):
 from ai4industry.competition import strip_type_tag
 if route!='R1' or visual or q.get('description') or q['question_type']!='single_choice' or len(q['options'])!=4:return False
 s=strip_type_tag(q['question']).casefold().strip()
 if len(s)>160 or re.search(r'\d|[=<>]|\b(?:không|sai|ngoại trừ|ngoại lệ|chính xác nhất|tốt nhất|đúng nhất|phù hợp nhất|tại sao|vì sao|nhận định|phát biểu|so sánh|tính toán|bao nhiêu|nếu|giả sử|hậu quả|khác biệt|kết luận|ưu điểm|nhược điểm|thứ tự|đồng thời|nhất)\b',s):return False
 if any(len(x)>90 or re.search(r'\b(?:tất cả|cả hai|không có|a và b|b và c)\b',x,re.I) for x in q['options'].values()):return False
 if wide and len(s)<=150 and all(len(x.split())<=12 for x in q['options'].values()) and re.search(r'(?:nào|gì|thế nào|như thế nào)\s*\?$',s):return True
 return all(len(x.split())<=7 for x in q['options'].values()) and bool(re.search(r'(?:là gì|được gọi là gì|viết tắt của(?: từ)? gì|thuộc lớp nào|thuộc tầng nào|thuộc loại nào|có tên là gì|(?:lớp|tầng|thiết bị|giao thức|khối|nhóm|loại|ký tự|đối tượng|hiện tượng|trạng thái|quy tắc) nào[^?]{0,65}|(?:hiện tượng|thiết bị|giao thức|ký hiệu) gì)\s*\?$',s))

def contradiction(raw,q):
 # Only explicit contradictory labels; no semantic inference from free-form reasoning.
 from ai4industry.competition import binary_options
 from ai4industry.scoring import parse
 if q['question_type']!='true_false' or not binary_options(q['options']):return False
 a=re.match(r'^\s*(?:\*\*)?(Đúng|Sai|True|False)(?:\*\*)?\s*[.:;—-]',raw,re.I)
 b=re.findall(r'(?im)^\s*FINAL\s*:\s*([^\n]+)\s*$',raw)
 return bool(a and len(b)==1 and parse(a[1],q) is not None and parse(b[0],q) is not None and parse(a[1],q)!=parse(b[0],q))

def first_complete(raw,q,cond,baseline):
 # Only accept a delimited, complete one-line answer; never stop on a prefix of a multi-answer vector.
 from ai4industry.prompt import extract_answer
 if cond=='R3' and raw.endswith('\n'):
  first=raw.splitlines()[0].strip()
  if re.fullmatch(r'FINAL\s*:\s*(?:[A-Z]|True|False)',first,re.I) and q['question_type']!='multi_answer':
   return extract_answer(first,q,'R3') is not None
 return baseline(raw,q,cond)

def install(mode):
 from ai4industry import engine,policy
 from ai4industry.prompt import extract_answer
 if mode not in MODES:raise ValueError(mode)
 flags=MODES[mode];v29.install('v29_combined_vision' if 'vision' in flags else 'v29_combined')
 if mode=='v29_combined':return
 if 'knowledge' in flags:
  old=v29.candidate
  def candidate(q,**kw):
   r=old(q,**kw)
   if r['status']!='unsupported':return r
   return calc_v210.candidate(q) if kw.get('formula',True) else r
  v29.candidate=candidate
 if 'early' in flags:
  oldstop=policy.first_final_complete
  policy.first_final_complete=lambda raw,q,cond='R3':first_complete(raw,q,cond,oldstop)
 if 'rag' in flags:
  oldcontext=policy.context_target
  def context(q):
   n=oldcontext(q)
   return min(850,n) if direct_eligible(q,policy.route(q),policy.needs_vision(q)) else n
  policy.context_target=context
  # Patch aliases imported at module scope, if any.
  for mod in list(sys.modules.values()):
   if mod is not None and getattr(mod,'__name__','').startswith('ai4industry.'):
    for k,v in list(vars(mod).items()):
     if v is oldcontext:setattr(mod,k,context)
 if flags & {'budget','direct','consistency'}:
  original=engine.AI4Industry._generate
  if list(inspect.signature(original).parameters)!=['self','q','evidence','cond','deadline']:
   raise RuntimeError('Unsupported FTReady _generate signature; use v29_combined')
  # Clone code with isolated globals: no process-wide temporary budget mutation.
  if 'output_cap' not in original.__code__.co_names or 'output_cap' not in original.__globals__:
   raise RuntimeError('FTReady output_cap hook unavailable; use v29_combined')
  cap0=original.__globals__['output_cap']
  def capped(cond,q):
   cap=cap0(cond,q)
   if cond=='R3' and 'direct' in flags:return min(cap,24)
   if 'budget' in flags:return min(cap,{'R1':64,'CALC':160}.get(cond,cap))
   return cap
  g=types.FunctionType(original.__code__,{**original.__globals__,'output_cap':capped},original.__name__,original.__defaults__,original.__closure__)
  g.__kwdefaults__=original.__kwdefaults__
  def generate(self,q,evidence,cond,deadline):
   # No direct mode for images, calculations, multi-answer or negation. Retain full original retry if needed.
   visual=bool(evidence.get('images') or evidence.get('image') or evidence.get('explicit_assets') or policy.needs_vision(q))
   direct='direct' in flags and direct_eligible(q,cond,visual,wide='direct_wide' in flags)
   chosen='R3' if direct else cond
   limited=capped(chosen,q)<cap0(chosen,q)
   # Do not alter the baseline's own R3 fallback path.
   if not direct and cond=='R3':limited=False
   first=(g if limited else original)(self,q,evidence,chosen,deadline)
   parsed=extract_answer(first['raw'],q,chosen)
   reason=None
   if (direct or limited) and (parsed is None or first.get('hit_max_new_tokens')):reason='invalid_or_cap'
   if 'consistency' in flags and contradiction(first['raw'],q):reason='explicit_label_conflict'
   # Returning R3 raw to a caller expecting R1 is safe only when it is a single FINAL line.
   if direct and not re.fullmatch(r'\s*FINAL\s*:\s*[A-Z]\s*',first['raw'],re.I):reason='direct_format'
   if reason and time.perf_counter()+1<deadline:
    alt=cond if reason!='explicit_label_conflict' else 'R3'
    second=original(self,q,evidence,alt,deadline)
    # Only use retry when it parses under the caller's original condition too; otherwise let baseline recovery run.
    second_valid=extract_answer(second['raw'],q,cond) is not None and not contradiction(second['raw'],q)
    selected=second if second_valid else first
    # If a direct attempt failed caller format, return baseline retry even if invalid to preserve its recovery path.
    if direct and extract_answer(first['raw'],q,cond) is None:selected=second
    result=dict(selected);result['condition']=cond
    for key in ('input_tokens','output_tokens','visual_tokens','preprocess_seconds','generation_seconds'):result[key]=first.get(key,0)+second.get(key,0)
    result['hit_max_new_tokens']=bool(first.get('hit_max_new_tokens') or second.get('hit_max_new_tokens'))
    result['v210_attempts']=[first,second];result['v210']={'direct':direct,'limited':limited,'retry':reason,'retry_selected':selected is second}
    return result
   first['v210']={'direct':direct,'limited':limited,'retry':None,'unresolved':reason};first['condition']=cond
   return first
  engine.AI4Industry._generate=generate
 init=engine.AI4Industry.__init__
 def identified(self,*args,**kwargs):
  init(self,*args,**kwargs)
  self.config={**self.config,'v210_experiment':{'mode':mode,'flags':sorted(flags),'files':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in FILES}}}
 engine.AI4Industry.__init__=identified

if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
 install(os.environ.get('AI4I_V210_MODE','v29_combined'))
 sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]]
 runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
