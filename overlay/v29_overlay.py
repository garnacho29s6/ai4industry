"""Experimental overlay: preserve runtime and its baseline fallback. Modes are isolated."""
import os,sys,time,runpy,hashlib,json
from pathlib import Path
from knowledge_engine import candidate
MODES={'v29_shadow','v29_formula','v29_fact','v29_combined','v29_rule','v29_vision','v29_combined_vision'}
def install(mode):
 from ai4industry import engine
 from ai4industry.scoring import parse
 assert mode in MODES
 if mode in ('v29_vision','v29_combined_vision'):
  import re
  from ai4industry import policy
  from ai4industry.visual import references
  old=policy.needs_vision
  incidental=re.compile(r'\b(?:tiếng nói và hình ảnh|âm thanh và hình ảnh|văn bản và hình ảnh|truyền hình ảnh|dữ liệu hình ảnh|xử lý hình ảnh)\b',re.I)
  detail=re.compile(r'\b(?:quan sát|trên hình|trong hình|hình vẽ|hình sau|hình trên|hình dưới|đồ thị|dạng sóng|mũi tên|sơ đồ|bảng|hình ảnh nào|hình ảnh sau)\b',re.I)
  def needs(q):
   txt=q['question']+' '+(q.get('description') or '')
   if not q.get('description') and incidental.search(txt) and not references(txt) and not detail.search(incidental.sub('',txt)):return False
   return old(q)
  for mod in list(sys.modules.values()):
   if mod is not None and getattr(mod,'__name__','').startswith('ai4industry.'):
    for k,v in list(vars(mod).items()):
     if v is old:setattr(mod,k,needs)
 original=engine.AI4Industry.predict_with_trace
 if getattr(original,'_v29',False):raise RuntimeError('overlay installed twice')
 def predict(self,question):
  start=time.perf_counter();q=engine.validate_question(question)
  try:r=candidate(q,formula=mode not in ('v29_fact','v29_rule'),facts=mode not in ('v29_formula','v29_rule'),rules=mode not in ('v29_formula','v29_fact')) if self.config.get('calculation_engine') and mode!='v29_vision' else {'status':'disabled'}
  except Exception as exc:r={'status':'engine_error','error':repr(exc)}
  elapsed=time.perf_counter()-start
  r['solver_seconds']=elapsed;r['mode']=mode
  # Keep baseline untouched when not fully verified, and always in shadow mode.
  if mode=='v29_shadow' or r['status']!='solved' or parse(r.get('answer'),q) is None or elapsed>0.2:
   out=original(self,question);out['v29']=r;out['seconds']+=elapsed;return out
  # Fast path produces the original trace contract, without RAG/generation.
  with self._lock:
   cuda=self.torch.cuda;cuda.synchronize();cuda.reset_peak_memory_stats()
   out={'id':q.get('id'),'answer':r['answer'],'raw':r['answer'],'valid':True,'gpu':self.gpu,'precision':self.precision,'vision_resolution':self.vision_resolution,'image_budgets':[],'route':'CALC' if any('target' in x for x in r['derivation']) else engine.route(q),'method':'calculation','calculation':r,'attempts':[],'context_sha256':None,'image_sha256':None,'image_assets':[],'vision_policy':'v29_fast_path','explicit_assets':[],'semantic_all':[],'selected':[],'semantic':[],'rankings':{'text':[],'semantic':[]},'input_tokens':0,'output_tokens':0,'visual_tokens':0,'context_tokens':0,'query_embedding_seconds':0.0,'query_tokens':0,'dense_query_truncated':False,'text_search_seconds':0.0,'semantic_search_seconds':0.0,'hit_max_new_tokens':False,'retrieval_seconds':0.0,'context_seconds':0.0,'preprocess_seconds':0.0,'generation_seconds':0.0,'peak_allocated_gib':cuda.max_memory_allocated()/2**30,'peak_reserved_gib':cuda.max_memory_reserved()/2**30,'v29':r}
   out['seconds']=time.perf_counter()-start;out['deadline_exceeded']=out['seconds']>self.config['request_budget_seconds'];return out
 predict._v29=True
 engine.AI4Industry.predict_with_trace=predict
 # Store overlay identity in protocol config to prevent mixing resumed runs.
 init=engine.AI4Industry.__init__
 def init_with_identity(self,*args,**kwargs):
  init(self,*args,**kwargs)
  self.config={**self.config,'v29_experiment':{'mode':mode,'files':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in ('v29_overlay.py','knowledge_engine.py','knowledge.json')}}}
 engine.AI4Industry.__init__=init_with_identity
if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
 install(os.environ.get('AI4I_V29_MODE','v29_shadow'))
 sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]]
 runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
