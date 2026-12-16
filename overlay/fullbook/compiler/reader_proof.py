"""Conservative reader-selected numeric evidence audit, never a native answer.
Only compare fully identical statement skeletons with one dimensioned quantity.
OCR provenance is not human verification. No NLI confidence becomes truth.
"""
import re,time,unicodedata
from .units import Q,parse
from .expert_evidence import scope_for
from ..bridge import blocks
DIMS=('voltage','current','resistance','distance','time','bit_rate','bandwidth','speed','information')
QUANTITY=re.compile(r'(?<![\w.,])'+Q+r'(?![\w/])')
def normal(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s).casefold()).strip().rstrip('.').strip()
def signature(s):
    s=s.strip();ms=list(QUANTITY.finditer(s))
    if len(ms)!=1:return None
    m=ms[0];prefix=normal(s[:m.start()]);suffix=normal(s[m.end():])
    # Only explicit equality statements. Thresholds, alternatives, approximate
    # values, ranges, negation and unnamed relations are not equality proofs.
    if not re.search(r'(?:\blà|\bbằng|=)$',prefix) or len(prefix)<8 or re.search(r'\b(?:không|xấp xỉ|khoảng|tối thiểu|tối đa|ít nhất|nhiều nhất|hoặc|đến|tới|từ)\b',prefix) or suffix:return None
    prefix=re.sub(r'\s*(?:\blà|\bbằng|=)$','',prefix).strip()
    vals=[]
    for dim in DIMS:
        try:v,_=parse(m.group(),dim);vals.append((dim,v))
        except (ValueError,ArithmeticError,KeyError):pass
    if len(vals)!=1:return None
    return prefix,*vals[0]

def audit(raw,ctx,hints):
    from sample_parser import split_sample
    from .neural_verifier import claims
    t=time.perf_counter();out={'status':'abstain','candidate':None,'automatic_answer_allowed':False,'checks':{},'scope':'reader_selected_exact_equality_only'}
    try:
        item=split_sample(raw)
        if not item:return out
        kind=item[0][1];_,stem,opts=item;parsed=claims(stem,opts,kind);scope,_=scope_for(stem)
        if not parsed or not scope:return out
        hypotheses,negative=parsed
        for label,claim in hypotheses.items():
            sig=signature(claim);comparisons=[]
            if not sig:continue
            for hint in hints.get(label,[]):
                bid=hint.get('source');b=blocks().get(bid,{})
                if bid not in ctx['binding'].get('matched_blocks',()) or tuple(b.get('heading_path',()))[:len(scope)]!=scope or b.get('source_issue') or b.get('blocked'):continue
                text=b.get('text','');a,e=hint.get('start'),hint.get('end')
                if type(a)is not int or type(e)is not int or not 0<=a<e<=len(text) or text[a:e]!=hint.get('text'):continue
                for m in re.finditer(r'[^.!?]+(?:[.!?](?=\s|$)|$)',text[a:e]):
                    # Reject partial sentence extraction; no lost qualifiers.
                    lo=a+m.start();hi=a+m.end()
                    if lo and text[:lo].rstrip()[-1:] not in '.!?':continue
                    if hi<len(text) and text[hi-1] not in '.!?':continue
                    ev=signature(m.group())
                    if not ev or ev[:2]!=sig[:2]:continue
                    comparisons.append({'source':bid,'pdf_pages':b.get('pdf_pages',[]),'evidence':m.group().strip(),'claim_value':str(sig[2]),'source_value':str(ev[2]),'dimension':sig[1],'state':'TRUE' if sig[2]==ev[2] else 'FALSE'})
            if comparisons and len({c['state'] for c in comparisons})==1:out['checks'][label]={'state':comparisons[0]['state'],'proofs':comparisons}
        if out['checks']:out['status']='scored'
        if set(out['checks'])==set(hypotheses):
            if kind=='true_false':out['candidate']=next((k for k,v in opts.items() if normal(v)==('đúng' if out['checks']['statement']['state']=='TRUE' else 'sai')),None)
            else:
                labels=[k for k in opts if out['checks'][k]['state']==('FALSE' if negative else 'TRUE')]
                if kind=='multi_answer' and len(labels)>=2:out['candidate']=labels
    except Exception as exc:out['reason']=type(exc).__name__+': '+str(exc)[:120]
    finally:out['latency_ms']=round((time.perf_counter()-t)*1000,3)
    return out
