"""Native runtime smoke, no GPU model call; source-derived fixtures, not holdout."""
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
from fullbook.compiler.text_claims import native_candidate
binding=runtime_binding(str(ROOT));warmup();configure(binding);text_warmup();v215_overlay.install('v215_balanced')
for row in json.load(open('/qa/v226_claim_cases.json')):
    raw=row['raw'];q,_=engine_probe(raw);token=_scope.set(split_sample(raw))
    try:
        q=engine.validate_question(q);gold=row['answer'];gold=','.join(gold) if isinstance(gold,list) else gold
        with request_context(binding):
            os.environ['AI4I_V226_CLAIM_MODE']='off';a=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
            os.environ['AI4I_V226_CLAIM_MODE']='guard';direct=native_candidate(q,binding);b=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
        assert direct.get('answer')==gold and parse(direct['answer'],q) is not None,(row['id'],direct)
        if a.get('status')!='unsupported':assert a==b,'Old solver changed'
        else:assert b.get('rule')=='v226_claim_table' and b.get('answer')==gold,(row['id'],b)
        print('CLAIM_NATIVE',json.dumps({'id':row['id'],'before':a.get('status'),'after':b.get('status'),'rule':b.get('rule'),'answer':b.get('answer')},ensure_ascii=False),flush=True)
    finally:_scope.reset(token)
