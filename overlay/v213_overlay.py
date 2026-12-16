"""Competitive text acceleration. Source-only routing; original budgets and evidence retained."""
import os,sys,re,time,types,inspect,runpy,hashlib,unicodedata
from pathlib import Path
import v212_overlay as prior
import v29_overlay as base
import calc_v213
MODES={'v213_speed':{'direct','short'},'v213_race':{'direct','race'},'v213_direct':{'direct'},'v213_short':{'short'},'v213_knowledge':set(),'v213_profile':{'profile'},'v213_baseline':set()}
FILES=('v213_overlay.py','calc_v213.py','competition_v213.py')
# Deliberately exclude complex questions, quantitative comparisons and explicit references.
COMPLEX=re.compile(r'\b(?:ngoại trừ|ngoại lệ|không đúng|không phải|không thể|sai|chưa|chẳng|tại sao|vì sao|giải thích|so sánh|tính|bao nhiêu|nếu|giả sử|hậu quả|khác biệt|ưu điểm|nhược điểm|thứ tự|đồng thời|điều kiện|trường hợp|phụ thuộc|tương ứng|lần lượt|khi|nhất|chỉ|duy nhất|ít nhất|tối đa|tối thiểu)\b',re.I)
NUMERIC=re.compile(r'\d|[=<>≤≥%]')
COMBINATION=re.compile(r'\b(?:tất cả|cả hai|không có|các phương án|các đáp án|[a-d]\s*(?:và|hoặc)\s*[a-d]|cả [a-d])\b',re.I)

def text_r1(q,cond,visual):
 return cond=='R1' and not visual and not q.get('description') and q['question_type'] in ('single_choice','true_false')

def direct_eligible(q,cond,visual):
 from ai4industry.competition import strip_type_tag,binary_options
 if not text_r1(q,cond,visual):return False
 if prior.eligible(q,cond,visual,True,True):return True
 s=unicodedata.normalize('NFC',strip_type_tag(q['question'])).strip()
 if len(s.split())>35 or len(s)>240 or NUMERIC.search(s) or COMPLEX.search(s):return False
 if q['question_type']=='true_false':
  return binary_options(q['options']) and not re.search(r'\b(?:không|mọi|luôn|tất cả|bất kỳ|hoặc)\b',s,re.I)
 return set(q['options'])==set('ABCD') and s.endswith('?') and not re.search(r'\bkhông\b',s,re.I) and all(len(x.split())<=18 and not COMBINATION.search(x) and not NUMERIC.search(x) for x in q['options'].values()) and len({x.casefold().strip() for x in q['options'].values()})==4

def short_eligible(q,cond,visual):
 return text_r1(q,cond,visual)

class TokenTiming:
 """Optional HF streamer: prompt callback then generated-token callbacks. No text output."""
 def __init__(self):self.started=time.perf_counter();self.first=None;self.last=None;self.calls=0;self.tokens=0
 def put(self,value):
  self.calls+=1
  if self.calls==1:return
  now=time.perf_counter();self.first=now if self.first is None else self.first;self.last=now;self.tokens+=int(value.numel())
 def end(self):pass
 def result(self):
  return {'ttft_seconds':None if self.first is None else self.first-self.started,'decode_seconds':None if self.first is None else self.last-self.first,'decode_tokens_per_second':(self.tokens-1)/(self.last-self.first) if self.tokens>1 and self.last>self.first else None,'profile_tokens':self.tokens,'note':'HF streamer callback wall time, includes synchronization/streaming overhead; profile-only variant.'}

def install(mode):
 if mode not in MODES:return prior.install(mode)
 from ai4industry import engine,policy
 from ai4industry.prompt import extract_answer
 flags=MODES[mode]
 prior.install('v212_speed' if mode in ('v213_profile','v213_baseline') else 'v212_knowledge')
 if mode not in ('v213_profile','v213_baseline'):
  prev=base.candidate
  def candidate(q,**kw):
   r=prev(q,**kw)
   if r['status']!='unsupported' or not kw.get('formula',True):return r
   return calc_v213.candidate(q)
  base.candidate=candidate
 original=engine.AI4Industry._generate
 if flags & {'direct','short'}:
  if list(inspect.signature(original).parameters)!=['self','q','evidence','cond','deadline'] or 'output_cap' not in original.__globals__:raise RuntimeError('Unsupported generation hook')
  oldcap=original.__globals__['output_cap']
  def clone(fn,**bindings):
   new=types.FunctionType(fn.__code__,{**fn.__globals__,**bindings},fn.__name__,fn.__defaults__,fn.__closure__);new.__kwdefaults__=fn.__kwdefaults__;return new
  direct_old=clone(original,output_cap=lambda cond,q:min(oldcap(cond,q),24) if cond=='R3' else oldcap(cond,q))
  # Preserve old direct cap; new direct uses original R3 cap. No R1 cap change.
  if 'short' in flags:
   inputs=engine.AI4Industry._model_inputs
   if 'prompt_for' not in inputs.__globals__ or 'prompt_for' not in inputs.__code__.co_names:raise RuntimeError('Unsupported prompt hook')
   oldprompt=inputs.__globals__['prompt_for'];needle='Tối đa một câu giải thích ngắn (20 từ).'
   def compact_prompt(q,context,cond):
    if cond!='R1':return oldprompt(q,context,cond)
    text=oldprompt(q,context,'R1')
    if needle not in text:raise RuntimeError('R1 prompt changed; use v213_direct')
    return text.replace(needle,'Chỉ ghi bằng chứng quyết định, tối đa 6 từ. Không chép đề hoặc phương án.',1)
   compact_inputs=clone(inputs,prompt_for=compact_prompt)
  def generate(self,q,evidence,cond,deadline):
   visual=bool(evidence.get('images') or evidence.get('image') or evidence.get('explicit_assets') or policy.needs_vision(q))
   direct='direct' in flags and (direct_eligible(q,cond,visual) or ('race' in flags and text_r1(q,cond,visual)))
   short=not direct and 'short' in flags and short_eligible(q,cond,visual)
   chosen='R3' if direct else cond
   if short:
    # The runtime lock serializes predictions. Keep R1 cap and stopping behavior identical.
    had='_model_inputs' in self.__dict__;saved=self.__dict__.get('_model_inputs')
    self._model_inputs=types.MethodType(compact_inputs,self)
    try:first=original(self,q,evidence,cond,deadline)
    finally:
     if had:self._model_inputs=saved
     else:self.__dict__.pop('_model_inputs',None)
   else:first=(direct_old if direct and prior.eligible(q,cond,visual,True,True) else original)(self,q,evidence,chosen,deadline)
   parsed=extract_answer(first['raw'],q,cond)
   valid=parsed is not None and (not direct or (extract_answer(first['raw'],q,'R3')==parsed and bool(re.fullmatch(r'\s*FINAL\s*:\s*(?:[A-Z]|True|False)\s*',first['raw'],re.I))))
   meta={'direct':direct,'short':short,'visual':visual,'first_valid':valid,'retry':None,'first_hit_cap':bool(first.get('hit_max_new_tokens'))}
   if (direct or short) and not valid and time.perf_counter()+1<deadline:
    second=original(self,q,evidence,cond,deadline);result=dict(second)
    for key in ('input_tokens','output_tokens','visual_tokens','preprocess_seconds','generation_seconds'):result[key]=first.get(key,0)+second.get(key,0)
    result['hit_max_new_tokens']=bool(first.get('hit_max_new_tokens') or second.get('hit_max_new_tokens'));result['v213_attempts']=[first,second];result['v213']={**meta,'retry':'invalid_format'};return result
   first['condition']=cond;first['v213']=meta;return first
  engine.AI4Industry._generate=generate
 if 'profile' in flags:
  def profile(self,q,evidence,cond,deadline):
   model=self.model;original_generate=model.generate;profiles=[]
   def wrapped(*a,**kw):
    timer=TokenTiming();kw['streamer']=timer
    try:return original_generate(*a,**kw)
    finally:profiles.append(timer.result())
   # predict_with_trace holds the runtime lock; restore even on exception.
   model.generate=wrapped
   try:result=original(self,q,evidence,cond,deadline);result['v213_profile']=profiles;return result
   finally:model.generate=original_generate
  engine.AI4Industry._generate=profile
 init=engine.AI4Industry.__init__
 def identified(self,*a,**kw):
  init(self,*a,**kw);self.config={**self.config,'v213_experiment':{'mode':mode,'flags':sorted(flags),'files':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in FILES}}}
 engine.AI4Industry.__init__=identified
if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
 install(os.environ.get('AI4I_V210_MODE','v213_speed'));sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]];runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
