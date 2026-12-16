"""Optional bounded QA hook; no changes to native candidate, no extra LLM calls."""
import os,json,functools

def install(module):
    if os.getenv('AI4I_V227_SHADOW','off')!='on':return
    old=module.candidate
    if getattr(old,'_dev227_shadow',False):return
    try:
        from .universal_reasoner import Engine
        engine=Engine() # build before serving; failure leaves baseline alone
    except Exception as exc:
        print('V227_DISABLED',type(exc).__name__,flush=True);return
    @functools.wraps(old)
    def wrapper(q,**kw):
        r=old(q,**kw)
        if not isinstance(r,dict) or r.get('status')!='unsupported' or q.get('description') or not kw.get('facts',True) or not kw.get('rules',True):return r
        try:
            from sample_parser import _scope
            from canonical_v2253 import strip_metadata
            from .text_reasoning import _REQUEST
            from .universal_reasoner import textclean
            item=_scope.get();ctx=_REQUEST.get()
            if not item or not ctx or not ctx.get('binding'):return r
            (_,kind),stem,opts=item
            if kind not in ('single_choice','multi_answer') or q.get('question_type')!=kind or q.get('options')!=opts or textclean(strip_metadata(q['question'],kind))!=textclean(stem):return r
            header='Chọn 1 đáp án' if kind=='single_choice' else 'Chọn nhiều đáp án'
            raw='Câu 1. ('+header+')\n'+stem+'\n'+'\n'.join(k+'. '+v for k,v in opts.items())
            report=engine.audit(raw,ctx['binding'],budget_ms=50)
            if report.get('entity'):print('V227_SHADOW',json.dumps(report,ensure_ascii=False),flush=True)
        except Exception as exc:print('V227_SHADOW_ERROR',type(exc).__name__,flush=True)
        return r
    wrapper._dev227_shadow=True;module.candidate=wrapper
