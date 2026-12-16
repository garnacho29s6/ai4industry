"""Revised competitive overlay: preserve original caps for normal/visual routes.
Direct is independently ablatable. No retry solely because a valid answer reached cap.
"""
import os,sys,runpy,time,re,types,inspect,hashlib,unicodedata
from pathlib import Path
import v29_overlay as base
import v211_overlay as prev
import v210_overlay as old
import calc_v212
MODES={'v212_knowledge':{'knowledge'},'v212_direct':{'direct'},'v212_direct_wide':{'direct','wide'},'v212_direct_text':{'direct','wide','text'},'v212_speed':{'knowledge','direct','wide','text'},'v212_budget128':{'budget128'},'v212_balanced':{'knowledge','direct','wide'},'v212_shadow':{'shadow'},'v212_consistency':{'consistency'},'v212_vision':{'vision'},'v212_rag':{'rag'}}
FILES=('v212_overlay.py','calc_v212.py','v211_overlay.py','calc_v211.py','advanced_formula_kb.json','v210_overlay.py','calc_v210.py','verified_formulas.json','verified_facts.json','symbol_registry.json')
BLOCK=re.compile(r'\d|[=<>≤≥]|\b(?:không|sai|ngoại trừ|ngoại lệ|chưa|chẳng|trừ|chỉ|nhất|tại sao|vì sao|nhận định|phát biểu|so sánh|tính|bao nhiêu|nếu|giả sử|hậu quả|khác biệt|kết luận|ưu điểm|nhược điểm|thứ tự|đồng thời|điều kiện|trường hợp|giữa|phụ thuộc|tương ứng|khi|nào sau đây đúng)\b',re.I)
BAD_OPTION=re.compile(r'\b(?:tất cả|cả hai|không có|các phương án|các đáp án|a và b|b và c|a hoặc b|cả a|cả b)\b',re.I)
# Expanded positive factual stems only; never use retrieved gold or benchmark-specific phrases.
FACTUAL=re.compile(r'(?:\blà gì|\b(?:gọi|ký hiệu|viết tắt) (?:là|của) gì|\b(?:thuộc|nằm ở|dùng|sử dụng|chứa|gồm|được dùng|được sử dụng|có|là|đảm nhiệm)\b[^?]{0,95}\b(?:nào|gì)(?:\s+sau đây)?|\b(?:tên|vai trò|chức năng|mục đích|nhiệm vụ|ý nghĩa|thành phần|đặc điểm)\b[^?]{0,95}\b(?:nào|gì)(?:\s+sau đây)?)\s*\?$',re.I)
def eligible(q,cond,visual=False,wide=False,text=False):
 from ai4industry.competition import strip_type_tag
 if cond!='R1' or visual or q.get('description') or q['question_type']!='single_choice' or set(q['options'])!=set('ABCD'):return False
 s=unicodedata.normalize('NFC',strip_type_tag(q['question'])).strip()
 if len(s)>180 or len(s.split())>30 or BLOCK.search(s):return False
 if any(len(v)>100 or BAD_OPTION.search(v) for v in q['options'].values()):return False
 if len({v.casefold().strip() for v in q['options'].values()})!=4:return False
 if old.direct_eligible(q,cond,visual,wide=False):return True
 if not wide or not all(len(v.split())<=12 for v in q['options'].values()):return False
 if FACTUAL.search(s):return True
 # Separate aggressive ablation: short positive text SC, not assumed factual.
 return text and len(s.split())<=27 and bool(re.search(r'(?:nào|gì|ra sao|thế nào|như thế nào)(?:\s+[^?]{0,80})?\s*\?$',s,re.I))

def install(mode):
 if mode not in MODES:return prev.install(mode)
 from ai4industry import engine,policy
 from ai4industry.prompt import extract_answer
 flags=MODES[mode]
 # Use proven fast path and optionally new graph. Vision/RAG remain isolated experiments.
 if 'vision' in flags:old.install('v210_vision')
 elif 'rag' in flags:old.install('v210_rag')
 elif flags & {'knowledge','shadow'}:
  if 'shadow' in flags:base.install('v29_combined')
  else:prev.install('v211_knowledge')
  prior=base.candidate
  def candidate(q,**kw):
   r=prior(q,**kw)
   if r['status']!='unsupported' or not kw.get('formula',True):return r
   x=calc_v212.candidate(q)
   if 'shadow' in flags:
    import calc_v210,calc_v211
    return {**r,'v212_shadow':{'v210':calc_v210.candidate(q),'v211':calc_v211.candidate(q),'v212':x}}
   return x if x['status']!='unsupported' else r
  base.candidate=candidate
 else:base.install('v29_combined')
 original=engine.AI4Industry._generate
 if list(inspect.signature(original).parameters)!=['self','q','evidence','cond','deadline'] or 'output_cap' not in original.__code__.co_names or 'output_cap' not in original.__globals__:
  raise RuntimeError('Unsupported FTReady generation hook')
 cap0=original.__globals__['output_cap']
 def clone(cap):
  f=types.FunctionType(original.__code__,{**original.__globals__,'output_cap':cap},original.__name__,original.__defaults__,original.__closure__);f.__kwdefaults__=original.__kwdefaults__;return f
 direct_gen=clone(lambda cond,q:min(cap0(cond,q),24) if cond=='R3' else cap0(cond,q))
 budget_gen=clone(lambda cond,q:min(cap0(cond,q),128) if cond=='R1' else cap0(cond,q))
 def generate(self,q,evidence,cond,deadline):
  visual=bool(evidence.get('images') or evidence.get('image') or evidence.get('explicit_assets') or policy.needs_vision(q))
  direct='direct' in flags and eligible(q,cond,visual,'wide' in flags,'text' in flags)
  # Only optional 128 experiment, never visual/MA/TF/CALC or ambiguous text.
  limited='budget128' in flags and eligible(q,cond,visual,True)
  if not direct and not limited:
   first=original(self,q,evidence,cond,deadline)
   first['v212']={'direct':False,'limited':False,'retry':None,'visual':visual,'explicit_conflict':old.contradiction(first['raw'],q) if 'consistency' in flags else None}
   return first
  chosen='R3' if direct else cond
  first=(direct_gen if direct else budget_gen)(self,q,evidence,chosen,deadline)
  parsed=extract_answer(first['raw'],q,cond)
  valid=parsed is not None and (not direct or (extract_answer(first['raw'],q,chosen)==parsed and bool(re.fullmatch(r'\s*FINAL\s*:\s*[A-Z]\s*',first['raw'],re.I))))
  # A complete valid answer remains valid at cap. No speculative second pass.
  reason=None if valid else 'invalid_direct' if direct else 'invalid_budget128'
  info={'direct':direct,'limited':limited,'retry':None,'visual':visual,'first_valid':valid,'first_hit_cap':bool(first.get('hit_max_new_tokens'))}
  if reason and time.perf_counter()+1<deadline:
   second=original(self,q,evidence,cond,deadline)
   result=dict(second);result['condition']=cond
   for key in ('input_tokens','output_tokens','visual_tokens','preprocess_seconds','generation_seconds'):result[key]=first.get(key,0)+second.get(key,0)
   result['hit_max_new_tokens']=bool(first.get('hit_max_new_tokens') or second.get('hit_max_new_tokens'))
   result['v212_attempts']=[first,second];result['v212']={**info,'retry':reason,'retry_valid':extract_answer(second['raw'],q,cond) is not None};return result
  first['condition']=cond;first['v212']={**info,'unresolved':reason};return first
 if flags & {'direct','budget128','consistency'}:engine.AI4Industry._generate=generate
 init=engine.AI4Industry.__init__
 def identified(self,*args,**kwargs):
  init(self,*args,**kwargs)
  self.config={**self.config,'v212_experiment':{'mode':mode,'flags':sorted(flags),'files':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in FILES}}}
 engine.AI4Industry.__init__=identified
if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
 install(os.environ.get('AI4I_V210_MODE','v212_balanced'))
 sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]]
 runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
