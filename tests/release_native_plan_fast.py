"""Native parser/precedence replay with real runtime binding, no GPU inference."""
import json,os
from pathlib import Path
import v215_overlay,v29_overlay
from ai4industry.runtime import ROOT
from ai4industry import engine
from ai4industry.scoring import parse
from sample_parser import engine_probe,split_sample,_scope
from fullbook.bridge import runtime_binding
from fullbook.compiler.runtime import warmup
from fullbook.compiler.guarded import configure
warmup();configure(runtime_binding(str(ROOT)));v215_overlay.install('v215_balanced')
rows=json.loads(Path('/qa/v226_dev256_cases.json').read_text())
expected={x['id'] for x in rows if x.get('group')=='planner_diagnostic'};actual=set()
for row in rows:
 raw=row['raw'];q,_=engine_probe(raw);token=_scope.set(split_sample(raw))
 try:
  q=engine.validate_question(q);os.environ['AI4I_V226_MODE']='guard';os.environ['AI4I_V226_PLAN_FAST']='off';a=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
  os.environ['AI4I_V226_PLAN_FAST']='guard';b=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
  if a.get('status')!='unsupported':assert a==b,'Old decision changed'
  if str(b.get('rule')).startswith('v226_plan_fast_'):
   actual.add(row['id']);assert b['answer']==row['answer'] and parse(b['answer'],q) is not None,(row['id'],b)
  print('NATIVE_PLAN_FAST',json.dumps({'id':row['id'],'before':a.get('status'),'after':b.get('status'),'rule':b.get('rule'),'answer':b.get('answer')},ensure_ascii=False),flush=True)
 finally:_scope.reset(token)
assert actual==expected,(actual,expected)
print('NATIVE_PLAN_FAST_PASS',len(actual))
