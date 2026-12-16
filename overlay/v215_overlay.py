"""Core competition candidate. Preserve FTReady runtime, one profile per process."""
import os,sys,runpy,hashlib,inspect
from pathlib import Path
import v214_review_overlay as review
import v213_overlay as gen
import v210_overlay as legacy

MODES={'v215_accuracy':'v214_review_knowledge','v215_balanced':'v214_review_speed',
       'v215_speed':'v214_review_speed','v215_race':'v214_review_speed',
       'v215_profile':'v214_review_speed','v215_tail':'v214_review_speed'}
FILES=('v215_overlay.py','parameter_audit.py','competition_v215.py','quick_v215.py','sample_parser.py','reliability_v224.py','calc_v224.py','fieldbus_v225.py','canonical_v2253.py','timing_v2253.py','fullbook/bridge.py','fullbook/graph.py','fullbook/typed_routes.py','fullbook/handoff_provenance.json')
_installed=None

def guarded_short(q,cond,visual):
    # Short reasoning on SC only; TF direct remains the validated conservative route.
    return q['question_type']=='single_choice' and gen.text_r1(q,cond,visual)

def install(mode):
    global _installed
    if _installed is not None:raise RuntimeError('Install exactly one profile per process')
    from sample_parser import install as install_sample_parser
    install_sample_parser()
    if mode not in MODES:
        review.install(mode);install_sample_parser();_installed=mode;return
    from ai4industry import engine
    from ai4industry.competition import binary_options
    original_direct=gen.direct_eligible
    if mode in ('v215_balanced','v215_profile','v215_race'):
        gen.short_eligible=guarded_short
    if mode=='v215_tail':
        gen.short_eligible=lambda q,cond,visual: q['question_type']=='single_choice' and cond=='R1'
    if mode=='v215_race':
        def expanded(q,cond,visual):
            # Experimental: all eligible nonvisual R1 SC. TF stays conservative.
            return original_direct(q,cond,visual) or (q['question_type']=='single_choice' and gen.text_r1(q,cond,visual))
        gen.direct_eligible=expanded
    if os.environ.get('AI4I_V226_TEXT_MODE','off')=='assist':
        try:
            from fullbook.compiler.text_reasoning import install_prompt_adapter
            print('V226_TEXT_HOOK',install_prompt_adapter(engine.AI4Industry._model_inputs),flush=True)
        except Exception as exc:print('V226_TEXT_HOOK_DISABLED',type(exc).__name__,flush=True)
    review.install(MODES[mode])
    from reliability_v224 import generation_retry
    import v29_overlay,calc_v224,fieldbus_v225,timing_v2253
    from canonical_v2253 import safe_matching_view
    old_candidate=v29_overlay.candidate
    def baseline_candidate(q,**kw):
        r=old_candidate(q,**kw)
        if r.get('status')=='unsupported' and kw.get('formula',True):r=calc_v224.candidate(q)
        if r.get('status')=='unsupported' and kw.get('facts',True) and kw.get('rules',True):r=fieldbus_v225.candidate(q)
        return r
    def candidate(q,**kw):
        r=baseline_candidate(q,**kw)
        # Preserve all previously verified decisions, including explicit conflicts.
        if r.get('status')!='unsupported':return r
        if q.get('description'):return r
        view=safe_matching_view(q)
        if view is None:return r
        if view!=q:
            normalized=baseline_candidate(view,**kw)
            if normalized.get('status')=='solved':return {**normalized,'input_view':'canonical_ocr'}
            if normalized.get('status')!='unsupported':return normalized
        if kw.get('formula',True):
            r=timing_v2253.candidate(q)
            if r.get('status')=='unsupported' and os.environ.get('AI4I_V226_MODE')=='guard':
                try:
                    from fullbook.compiler.guarded import native_candidate
                    r=native_candidate(q)
                except Exception:return r
        if r.get('status')=='unsupported' and kw.get('facts',True) and kw.get('rules',True) and os.environ.get('AI4I_V226_TEXT_PROOF','off')=='guard':
            try:
                from fullbook.compiler.text_reasoning import _REQUEST
                from fullbook.compiler.text_parity_proof import native_candidate as proof_candidate
                ctx=_REQUEST.get()
                if ctx is not None and ctx['binding']:
                    result=proof_candidate(q,ctx['binding'])
                    if result.get('status')=='solved':return result
            except Exception as exc:
                print('V226_TEXT_PROOF_ERROR',type(exc).__name__,flush=True)
        if r.get('status')=='unsupported' and kw.get('facts',True) and kw.get('rules',True) and os.environ.get('AI4I_V226_CLAIM_MODE','off') in ('shadow','guard'):
            try:
                from fullbook.compiler.text_reasoning import _REQUEST
                from fullbook.compiler.text_claims import native_candidate as claim_candidate
                ctx=_REQUEST.get()
                if ctx is not None and ctx['binding']:
                    result=claim_candidate(q,ctx['binding'])
                    if result.get('status')=='solved':return result
            except Exception as exc:
                print('V226_CLAIM_ERROR',type(exc).__name__,flush=True)
        if r.get('status')=='unsupported' and kw.get('facts',True) and kw.get('rules',True) and os.environ.get('AI4I_V226_SEMANTIC_CLAIM','off')=='guard':
            try:
                from fullbook.compiler.text_reasoning import _REQUEST
                from fullbook.compiler.semantic_claim import native_candidate as semantic_candidate
                ctx=_REQUEST.get()
                if ctx is not None and ctx['binding']:
                    result=semantic_candidate(q,ctx['binding'])
                    if result.get('status')=='solved':return result
            except Exception as exc:
                print('V226_SEMANTIC_CLAIM_ERROR',type(exc).__name__,flush=True)
        return r
    v29_overlay.candidate=candidate
    # DEV2.7 optional advisory observer; baseline candidate remains authoritative.
    from fullbook.compiler.universal_shadow import install as install_v227_shadow
    install_v227_shadow(v29_overlay)
    original=engine.AI4Industry._generate
    if list(inspect.signature(original).parameters)!=['self','q','evidence','cond','deadline']:
        raise RuntimeError('Unsupported generation signature')
    def generate(self,q,evidence,cond,deadline):
        profiles=[]
        if mode=='v215_profile':
            model=self.model;old=model.generate
            def timed(*a,**kw):
                if kw.get('streamer') is not None:raise RuntimeError('Unexpected pre-existing streamer')
                timer=gen.TokenTiming();kw['streamer']=timer
                try:return old(*a,**kw)
                finally:profiles.append(timer.result())
            model.generate=timed
            try:r=original(self,q,evidence,cond,deadline)
            finally:model.generate=old
            r['v213_profile']=profiles
        else:r=original(self,q,evidence,cond,deadline)
        if mode!='v215_profile':r=generation_retry(original,self,q,evidence,cond,deadline,r)
        # Detection only: explicit opposing labels are not sufficient to repair semantic errors.
        conflict=legacy.contradiction(r.get('raw',''),q)
        r['v215']={'mode':mode,'explicit_conflict':bool(conflict),
                    'tf_short_guard':mode in ('v215_balanced','v215_profile','v215_race','v215_tail') and q['question_type']=='true_false',
                    'auto_flip':False}
        return r
    engine.AI4Industry._generate=generate
    init=engine.AI4Industry.__init__
    def identified(self,*a,**kw):
        init(self,*a,**kw)
        self.config={**self.config,'v215_experiment':{'mode':mode,'base':MODES[mode],
          'files':{n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in FILES}}}
    engine.AI4Industry.__init__=identified
    install_sample_parser()
    _installed=mode

if __name__=='__main__':
    root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
    install(os.environ.get('AI4I_V210_MODE','v215_balanced'))
    sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]]
    runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
