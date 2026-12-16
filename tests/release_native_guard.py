import json,os
import v215_overlay,v29_overlay
from ai4industry.runtime import ROOT
from ai4industry import engine
from ai4industry.scoring import parse
from sample_parser import engine_probe,split_sample,_scope
from fullbook.bridge import runtime_binding
from fullbook.compiler.runtime import warmup
from fullbook.compiler.guarded import configure
warmup();configure(runtime_binding(str(ROOT)));v215_overlay.install('v215_balanced')
for row in json.load(open('/qa/v226_guard_raw.json')):
 raw=row['raw'];q,_=engine_probe(raw);token=_scope.set(split_sample(raw))
 try:
  q=engine.validate_question(q);os.environ['AI4I_V226_MODE']='off';a=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
  os.environ['AI4I_V226_MODE']='guard';b=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
  if a.get('status')!='unsupported':assert a==b, 'Old solver changed'
  if b.get('status')=='solved':assert parse(b.get('answer'),q) is not None,'Native answer rejected'
  print('GUARD_NATIVE '+json.dumps({'id':row['id'],'before':a.get('status'),'after':b.get('status'),'answer':b.get('answer'),'rule':b.get('rule'),'reason':b.get('reason')},ensure_ascii=False),flush=True)
 finally:_scope.reset(token)
