"""Actual FTReady parser + overlay gate, no GPU model inference or answer-key injection."""
import os,json
import v215_overlay,v29_overlay
from ai4industry import engine
from ai4industry.runtime import ROOT
from ai4industry.scoring import parse
from sample_parser import engine_probe,split_sample,_scope
from fullbook.bridge import runtime_binding
from fullbook.compiler.runtime import warmup
from fullbook.compiler.guarded import configure
from fullbook.compiler.text_reasoning import request_context,warmup as text_warmup
binding=runtime_binding(str(ROOT));warmup();configure(binding);text_warmup();v215_overlay.install('v215_balanced')
cases=json.load(open('/qa/v226_dev2_text_cases.json'))
for row in cases:
 raw=row['raw'];q,_=engine_probe(raw);token=_scope.set(split_sample(raw))
 try:
  q=engine.validate_question(q)
  with request_context(binding):
   os.environ['AI4I_V226_TEXT_PROOF']='off';a=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
   os.environ['AI4I_V226_TEXT_PROOF']='guard';b=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
  if a.get('status')!='unsupported':assert a==b,'Old solver changed'
  active=b.get('rule')=='v226_text_proof_parity'
  if row['id']=='dev2-text-12':
   assert a.get('status')=='unsupported' and active,(a,b)
   assert b['answer']=='A,B,D' and parse(b['answer'],q) is not None,'Native answer rejected'
  else:assert not active,'Unexpected activation on non-parity case'
  print('TEXT_PROOF_NATIVE',json.dumps({'id':row['id'],'before':a.get('status'),'after':b.get('status'),'rule':b.get('rule'),'answer':b.get('answer')},ensure_ascii=False),flush=True)
 finally:_scope.reset(token)
