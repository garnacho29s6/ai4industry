"""Single resident engine, same-origin browser UI. No question cache or benchmark assets."""
import os,time,threading,json,inspect,traceback
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from starlette.concurrency import run_in_threadpool

class Service:
 def __init__(self,ai):
  self.ai=ai;self.lock=threading.Lock();self.ids=self.identity();self.fullbook_binding=None;self.v226_ready=False;self.v226_text_ready=False;self.neural_verifier=None;self.dev28_engine=None;self.dev28_reader=None
  if os.environ.get('AI4I_FULLBOOK_MODE','shadow')=='shadow':
   try:
    from fullbook.bridge import verify_bank,runtime_binding,binding_summary
    from ai4industry.runtime import ROOT
    checked=verify_bank();self.fullbook_binding=runtime_binding(str(ROOT))
    print('FULLBOOK_READY',json.dumps({**checked,**binding_summary(self.fullbook_binding)},ensure_ascii=False),flush=True)
   except Exception as exc:print('FULLBOOK_DISABLED',type(exc).__name__,flush=True)
  if os.environ.get('AI4I_V226_MODE','off') in ('shadow','compare_all','guard'):
   try:
    from fullbook.compiler.runtime import warmup
    info=warmup();self.v226_ready=True
    if os.environ.get('AI4I_V226_MODE')=='guard':
     from fullbook.compiler.guarded import configure
     configure(self.fullbook_binding)
    print('V226_READY',json.dumps(info),flush=True)
   except Exception as exc:print('V226_DISABLED',type(exc).__name__,flush=True)
  if os.environ.get('AI4I_V226_TEXT_MODE','off') in ('shadow','assist') and self.fullbook_binding is not None:
   try:
    from fullbook.compiler.text_reasoning import warmup as text_warmup
    info=text_warmup();self.v226_text_ready=True;print('V226_TEXT_READY',json.dumps(info),flush=True)
   except Exception as exc:print('V226_TEXT_DISABLED',type(exc).__name__,flush=True)
  if os.environ.get('AI4I_V228_SHADOW','off')=='on' and self.fullbook_binding is not None:
   try:
    from fullbook.compiler.universal_reasoner import Engine
    self.dev28_engine=Engine()
    print('V228_READY',json.dumps(self.dev28_engine.kb.inventory(),ensure_ascii=False),flush=True)
   except Exception as exc:print('V228_DISABLED',type(exc).__name__,flush=True)
 def dev28_audit(self,raw,context=None):
  if self.dev28_engine is None:return {'status':'abstain','candidate':None,'automatic_answer_allowed':False,'reason':'DEV2.8 disabled'}
  from fullbook.compiler.adaptive_semantic import run
  return run(raw,self.fullbook_binding,engine=self.dev28_engine,ai=self.ai,reader=self.dev28_reader,ctx=context)
 def identity(self):return tuple(id(getattr(self.ai,k)) for k in ('model','encoder','builder','indexes','emb','processor'))
 def solve(self,raw):
  if not raw.strip() or len(raw)>65536:raise ValueError('Prompt trống hoặc quá dài')
  with self.lock:
   start=time.perf_counter()
   from sample_parser import checked_predict
   choice_report=None;neural_report=None;compact_report=None;expert_input=None;expert_baseline_seconds=None;dev28_report=None
   if self.v226_text_ready and os.environ.get('AI4I_V226_TEXT_MODE','off')=='assist' and self.fullbook_binding is not None:
    from fullbook.compiler.text_reasoning import request_context,_REQUEST
    with request_context(self.fullbook_binding):
     r=checked_predict(self.ai,raw,output_style='human',tii_mode='guard')
     if os.environ.get("AI4I_V226_EXPERTS","off")=="capture":
      expert_baseline_seconds=time.perf_counter()-start
      try:
       from fullbook.compiler.all_experts import export
       expert_input=export(r,_REQUEST.get())
       if expert_input is None and (r.get('v29') or {}).get('rule')=='v226_semantic_claim':
        from sample_parser import split_sample
        from canonical_v2253 import layout
        item=split_sample(raw)
        if item:
         kind,stem,opts=item
         expert_input={'nli_input':({'question':layout(stem),'question_type':kind[1],'options':opts},'',{}),'binding':{'matched_blocks':sorted(self.fullbook_binding.get('matched_blocks',()))},'capture_kind':'native_source_only'}
      except Exception as exc:print("V226_EXPERT_EXPORT_ERROR",type(exc).__name__,flush=True)
     if os.environ.get("AI4I_V226_NLI","off")=="shadow":
      try:
       from fullbook.compiler.neural_verifier import experiment as nli_experiment
       neural_report=nli_experiment(raw,r,_REQUEST.get(),self.neural_verifier)
       if neural_report is not None:print("V226_NLI",json.dumps(neural_report,ensure_ascii=False),flush=True)
      except Exception as exc:print("V226_NLI_ERROR",type(exc).__name__,flush=True)
     if os.environ.get("AI4I_V226_CHOICE","off")!="off":
      from fullbook.compiler.choice_funnel import experiment
      baseline_seconds=time.perf_counter()-start
      r,choice_report=experiment(raw,r,_REQUEST.get(),self.ai)
      if choice_report is not None:
       choice_report["baseline_seconds"]=baseline_seconds
       print("V226_CHOICE",json.dumps(choice_report,ensure_ascii=False),flush=True)
   else:r=checked_predict(self.ai,raw,output_style='human',tii_mode='guard')
   if self.v226_ready and os.environ.get("AI4I_V226_COMPACT","off") in ("shadow","select"):
    try:
     if os.environ.get('AI4I_V226_COMPACT')=='select':
      from fullbook.compiler.plan_selection import experiment as compact_experiment
     else:
      from fullbook.compiler.compact_planner import experiment as compact_experiment
     compact_report=compact_experiment(raw,r,self.fullbook_binding,self.ai)
     if compact_report is not None:print("V226_COMPACT",json.dumps(compact_report,ensure_ascii=False,default=str),flush=True)
    except Exception as exc:print("V226_COMPACT_ERROR",type(exc).__name__,flush=True)
   if self.dev28_engine is not None and r.get('valid') and not (r.get('v29') or {}).get('rule') and r.get('method')!='calculation' and not r.get('visual_tokens') and not r.get('image_assets'):
    try:
     dev28_report=self.dev28_audit(raw,expert_input)
     if dev28_report.get('entity'):print('V228_SHADOW',json.dumps(dev28_report,ensure_ascii=False),flush=True)
    except Exception as exc:print('V228_ERROR',type(exc).__name__,flush=True)
   if self.identity()!=self.ids:raise RuntimeError('Model resource identity changed')
   if self.fullbook_binding is not None:
    try:
     from fullbook.bridge import shadow
     report=shadow(raw,r,self.fullbook_binding)
     print('FULLBOOK_SHADOW',json.dumps(report,ensure_ascii=False,default=str),flush=True)
    except Exception as exc:print('FULLBOOK_SHADOW_ERROR',type(exc).__name__,flush=True)
   if self.v226_ready:
    try:
     from fullbook.compiler.runtime import from_raw
     report=from_raw(raw,self.fullbook_binding,r)
     if report is not None:print('V226_SHADOW',json.dumps(report,ensure_ascii=False,default=str),flush=True)
     if os.environ.get('AI4I_V226_PLANNER','off') in ('trace','diagnostic'):
      from fullbook.compiler.planner import experiment
      planned=experiment(raw,r,report,self.ai)
      if planned is not None:print('V226_PLANNER',json.dumps(planned,ensure_ascii=False,default=str),flush=True)
    except Exception as exc:print('V226_SHADOW_ERROR',type(exc).__name__,flush=True)
   if self.v226_text_ready and os.environ.get('AI4I_V226_TEXT_MODE','off')=='shadow':
    try:
     from fullbook.compiler.text_reasoning import from_raw as text_probe
     evidence=text_probe(raw,self.fullbook_binding,r)
     if evidence is not None:print('V226_TEXT_SHADOW',json.dumps(evidence,ensure_ascii=False,default=str),flush=True)
    except Exception as exc:print('V226_TEXT_ERROR',type(exc).__name__,flush=True)
   return {'valid':bool(r.get('valid')),'answer':r.get('answer') if r.get('valid') else None,'canonical_answer':r.get('canonical_answer'),'route':r.get('route'),'method':r.get('method'),'solver_rule':(r.get('v29') or {}).get('rule'),'visual_tokens':r.get('visual_tokens',0),'image_assets':r.get('image_assets',[]),'seconds':time.perf_counter()-start,'parser_policy':r.get('parser_policy','native'),'tii_effective_mode':r.get('tii_effective_mode',r.get('tii_mode')),'tii_guard_agreement':r.get('tii_guard_agreement'),**({'choice_report':choice_report} if choice_report is not None else {}),**({'neural_report':neural_report} if neural_report is not None else {}),**({'compact_report':compact_report} if compact_report is not None else {}),**({'expert_input':expert_input} if expert_input is not None else {}),**({'expert_baseline_seconds':expert_baseline_seconds} if expert_baseline_seconds is not None else {}),**({'dev28_report':dev28_report} if dev28_report is not None else {})}
def warmup_prompts():
 # Standard explicit tags and one option per line, not ambiguous inline punctuation.
 return ('Câu 1. (Chọn 1 đáp án)\nSố nào là số nguyên dương?\n\nA. -2\nB. 0\nC. 3\nD. -1', 'Câu 2. (Chọn nhiều đáp án)\nChọn các số dương?\n\nA. 1\nB. -2\nC. 3\nD. -4')

def create_app(svc=None):
 state={'svc':svc,'ready':svc is not None,'error':None,'budget':None}
 def load():
  from ai4industry.runtime import ROOT,offline_env
  from ai4industry import AI4Industry
  from release_v215 import check_runtime,check_overlay
  from quick_v215 import probe
  from audit_budget import audit
  import v215_overlay
  offline_env();adapter=Path(os.environ.get('AI4I_ADAPTER','/app/epoch_2'))
  check_runtime(ROOT,adapter);check_overlay()
  from sample_parser import install as install_sample_parser,probe_guard,regression_prompts
  install_sample_parser();checks=probe()
  if not all(x['passed'] for x in checks if x['required']):raise RuntimeError('Quick Mode contract failed')
  budget=audit(ROOT/'models',adapter,ROOT);state['budget']=budget
  print('PARAMETER_AUDIT',json.dumps(budget),flush=True)
  if not budget['checkpoint_budget_pass']:raise RuntimeError('Parameter audit unresolved; no READY')
  from ai4industry.competition import parse_raw
  text_prompt,multi_prompt=warmup_prompts()
  for prompt,kind in ((text_prompt,'single_choice'),(multi_prompt,'multi_answer')):
   q,_=parse_raw(prompt)
   if q['question_type']!=kind or list(q['options'])!=list('ABCD'):raise RuntimeError('Warmup parser contract failed')
  print('WARMUP_PARSER_OK',flush=True)
  v215_overlay.install('v215_balanced');probe_guard();print('STRUCTURED_TII_POLICY_OK',flush=True)
  ai=AI4Industry(adapter=adapter,precision='nf4-fp16',vision_resolution='fixed512')
  if 'tii_mode' not in inspect.signature(ai.predict_raw_with_trace).parameters:raise RuntimeError('Actual FTReady required')
  svc=Service(ai)
  if os.environ.get("AI4I_V226_NLI","off")=="shadow":
   try:
    from fullbook.compiler.neural_verifier import Verifier
    svc.neural_verifier=Verifier(os.environ["AI4I_V226_NLI_PATH"],budget)
    budget["experimental_nli"]=svc.neural_verifier.audit
    print("V226_NLI_READY",json.dumps(svc.neural_verifier.audit),flush=True)
   except Exception as exc:
    budget["experimental_nli_error"]=type(exc).__name__+": "+str(exc)[:150]
    print("V226_NLI_DISABLED",json.dumps(budget["experimental_nli_error"]),flush=True)
  if svc.dev28_engine is not None and os.environ.get('AI4I_V228_READER','off')=='on':
   try:
    import torch
    from fullbook.compiler.all_experts import Reader
    free,total=torch.cuda.mem_get_info()
    budget['dev28_reader_free_before_bytes']=free
    # FP16 checkpoint + load/activation headroom. No forced CPU fallback.
    if free<3*1024**3:raise RuntimeError('insufficient resident GPU headroom (3 GiB)')
    reader=Reader(os.environ.get('AI4I_V228_READER_PATH','/app/experimental_models/vimrc'),budget)
    if reader.device!='cuda':raise RuntimeError('resident CUDA reader required')
    reader.score('Một byte gồm bao nhiêu bit?',['Một byte gồm tám bit.'])
    svc.dev28_reader=reader
    budget['dev28_reader']=reader.audit
    budget['dev28_reader_free_after_bytes']=torch.cuda.mem_get_info()[0]
    print('V228_READER_READY',json.dumps(reader.audit),flush=True)
   except Exception as exc:
    budget['dev28_reader_error']=type(exc).__name__+': '+str(exc)[:150]
    svc.dev28_reader=None
    if 'reader' in locals():del reader
    try:
     import torch
     torch.cuda.empty_cache()
    except Exception:pass
    print('V228_READER_DISABLED',json.dumps(budget['dev28_reader_error']),flush=True)
  # Warm-up once, not during request. Synthetic only.
  valid=0;prompts=(text_prompt,multi_prompt,*regression_prompts())
  for raw in prompts:
   r=svc.solve(raw);valid+=bool(r['valid'])
   if not r['valid']:print('WARMUP_MODEL_INVALID',flush=True)
  if not valid:raise RuntimeError('No valid inference in warmup; engine not ready')
  print(f'WARMUP_VALID {valid}/{len(prompts)}',flush=True)
  state.update(svc=svc,ready=True)
 @asynccontextmanager
 async def lifespan(app):
  if state['svc'] is None:
   try:await run_in_threadpool(load)
   except Exception as e:state['error']=str(e);traceback.print_exc();print('STARTUP FAILED',repr(e),flush=True)
  yield
 app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
 web=Path(__file__).parent/'web'
 @app.get('/')
 def index():return FileResponse(web/'index.html')
 @app.get('/app.js')
 def js():return FileResponse(web/'app.js',media_type='application/javascript')
 @app.get('/style.css')
 def css():return FileResponse(web/'style.css',media_type='text/css')
 app.mount('/vendor',StaticFiles(directory=web/'vendor'),name='vendor')
 app.mount('/assets',StaticFiles(directory=web/'assets',check_dir=False),name='assets') if (web/'assets').is_dir() else None
 @app.get('/math_rules.json')
 def math_rules():return FileResponse(web/'math_rules.json',media_type='application/json')
 @app.get('/MATH_INPUT_RULES.md')
 def math_guide():return FileResponse(web/'MATH_INPUT_RULES.md',media_type='text/markdown')
 @app.get('/health/ready')
 def ready():return JSONResponse({'ready':state['ready'],'profile':'v215_balanced','budget':state['budget'],'error':state['error']},status_code=200 if state['ready'] else 503)
 def get():
  if not state['ready']:raise HTTPException(503,'Engine chưa READY')
  return state['svc']
 class Text(BaseModel):
  raw:str=Field(min_length=1,max_length=65536)
  model_config={"extra":"forbid"}
 @app.post('/api/parse')
 def parse_text(x:Text):
  try:
   from sample_parser import canonical_question
   return canonical_question(x.raw)
  except ValueError as e:raise HTTPException(422,str(e))
 @app.post('/api/dev28/audit')
 def dev28_probe(x:Text):
  if os.environ.get('AI4I_V228_SHADOW','off')!='on':raise HTTPException(404,'Not enabled')
  service=get()
  with service.lock:return service.dev28_audit(x.raw)
 @app.post('/api/text')
 def text(x:Text):
  try:
   from sample_parser import structured_request
   svc=get()
   with structured_request(x.raw) as parsed:
    result=svc.solve(x.raw)
   return {**result,'parsed':parsed} if parsed is not None else result
  except HTTPException:raise
  except ValueError as e:raise HTTPException(422,str(e))
  except Exception as e:
   traceback.print_exc()
   # A request failure must not terminate the resident worker. Fatal GPU
   # errors are surfaced separately; do not silently claim healthy hardware.
   low=str(e).lower()
   if any(x in low for x in ('device-side assert','illegal memory access','cuda driver','device lost','cuda error: unknown error')):
    state.update(ready=False,error='GPU runtime failure; restart required')
    raise HTTPException(503,'GPU gặp lỗi nghiêm trọng; cần khởi động lại dịch vụ')
   if 'out of memory' in low:
    try:
     import torch
     if torch.cuda.is_available():torch.cuda.empty_cache()
    except Exception:pass
   raise HTTPException(500,'Không xử lý được câu này; có thể tiếp tục với câu khác')
 return app
app=create_app()
