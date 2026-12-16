"""Request-local recovery. Never guess a label or consult evaluation data."""
import re, time
from contextvars import ContextVar
_retry=ContextVar('v224_retry',default=False)

def parse_explicit(raw,kind,options):
    if not isinstance(raw,str):return None
    keys=list(options)
    if kind=='true_false' and (len(keys)!=2 or {v.casefold().strip().rstrip('.') for v in options.values()}!={'đúng','sai'}):return None
    # Complete binary vector, exactly once per option, nothing else.
    if kind=='multi_answer' and re.fullmatch(r'\s*[A-F]\s*:\s*[01](?:[\s,;]+[A-F]\s*:\s*[01])*\s*',raw,re.I):
        pairs=re.findall(r'([A-F])\s*:\s*([01])',raw.upper())
        if len(pairs)!=len(keys) or set(k for k,v in pairs)!=set(keys):return None
        selected=[k for k,v in pairs if v=='1']
    else:
        finals=re.findall(r'(?im)^\s*FINAL\s*:\s*([^\r\n]+)\s*$',raw)
        if len(finals)!=1:return None
        answer=finals[0].strip().rstrip('.').strip()
        if kind=='true_false' and answer.casefold() in ('true','false','đúng','sai'):
            target='đúng' if answer.casefold() in ('true','đúng') else 'sai'
            selected=[k for k,v in options.items() if v.casefold().strip().rstrip('.')==target]
        elif re.fullmatch(r'[A-F](?:[ ,;/]+[A-F])*',answer,re.I):selected=re.findall('[A-F]',answer.upper())
        else:return None
    if len(set(selected))!=len(selected) or not set(selected)<=set(keys):return None
    if kind=='multi_answer' and not 2<=len(selected)<=len(keys):return None
    if kind!='multi_answer' and len(selected)!=1:return None
    return tuple(sorted(selected))

def recover_trace(result,item,style):
    if result.get('valid'):return result
    (_,kind),stem,options=item
    candidates=set()
    for a in [*result.get('attempts',[]),result]:
        if a.get('hit_max_new_tokens'):continue
        hit=parse_explicit(a.get('raw'),kind,options)
        if hit:candidates.add(hit)
    if len(candidates)!=1:return result
    labels=next(iter(candidates));q={'question':stem,'question_type':kind,'options':options}
    # Preserve native scoring/format contract, never turn an unparseable result into a guess.
    from ai4industry.scoring import parse
    from ai4industry.competition import format_answer
    canonical=','.join(labels)
    if kind=='true_false':canonical='True' if options[labels[0]].strip().casefold().rstrip('.')=='đúng' else 'False'
    try:
        if parse(canonical,q) is None:return result
        rendered=format_answer(canonical,q,style)
        if rendered is None:return result
    except (ValueError,TypeError,KeyError):return result
    return {**result,'valid':True,'answer':rendered,'canonical_answer':canonical,'v224_output_recovery':'unique_complete_attempt','method':'recovered_explicit'}

def generation_retry(original,self,q,evidence,cond,deadline,first):
    """One bounded retry only for a truncated output. Same evidence, no reload."""
    if not first.get('hit_max_new_tokens') or _retry.get() or time.perf_counter()+3>=deadline:return first
    from sample_parser import _scope_match
    if _scope_match(q['question'],q['options']) is None:return first
    from ai4industry.prompt import extract_answer
    if extract_answer(first.get('raw',''),q,cond) is not None:return first
    _retry.set(True)
    alternate='OWC' if q['question_type']=='multi_answer' else 'R3'
    try:
        second=original(self,q,evidence,alternate,deadline)
    except (ValueError,TimeoutError) as exc:
        return {**first,'v224_retry_error':str(exc)}
    valid=extract_answer(second.get('raw',''),q,cond) is not None and not second.get('hit_max_new_tokens')
    selected=dict(second if valid else first)
    for k in ('input_tokens','output_tokens','visual_tokens','preprocess_seconds','generation_seconds'):
        selected[k]=first.get(k,0)+second.get(k,0)
    selected['condition']=cond;selected['v224_attempts']=[first,second];selected['v224_retry_selected']=valid
    return selected
