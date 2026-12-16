"""Exact unit-aware option comparison; explicit rounding only. Unknown != false."""
import re
from fractions import Fraction as F
from .units import parse
from .constraints import State
from canonical_v2253 import matching_text

def match(value,semantic,options,*,approximate=False,precision=None,prefixes=()):
    if not isinstance(options,dict) or not 2<=len(options)<=6 or list(options)!=list('ABCDEF'[:len(options)]):raise ValueError('option structure')
    v=F(value);checks={};parsed={}
    if approximate and precision is None:return {'status':'unknown','reason':'approximate result without explicit precision','checks':{}}
    for label,text in options.items():
        try:
            s=matching_text(text).strip().rstrip('.')
            for prefix in prefixes:
                m=re.match(re.escape(prefix)+r'\s*(?:là|=|bằng)\s*',s,re.I)
                if m:s=s[m.end():];break
            n,_=parse(s,semantic);parsed[label]=n
            # Explicit absolute tolerance only, in canonical unit; no nearest-option heuristic.
            checks[label]=State.PASS.value if (abs(v-n)<=F(precision)/2 if approximate else v==n) else State.FAIL.value
        except (ValueError,TypeError,KeyError):checks[label]=State.UNKNOWN.value
    hit=[k for k,v in checks.items() if v=='PASS']
    if 'UNKNOWN' in checks.values() or len(hit)!=1 or len(set(parsed.values()))!=len(parsed):return {'status':'unknown','checks':checks,'reason':'ambiguous, unmatched or unparsed option'}
    return {'status':'candidate','answer':hit[0],'checks':checks}

def verify_options(states,question_type):
    """Only exact option proofs from a separately scoped verifier. No closed-world inference."""
    if not states or not 2<=len(states)<=6 or list(states)!=list('ABCDEF'[:len(states)]) or any(x not in (State.PASS,State.FAIL) for x in states.values()):return None
    labels=[k for k,v in states.items() if v==State.PASS]
    if question_type=='single_choice':return labels[0] if len(labels)==1 else None
    if question_type=='multi_answer':return labels if len(labels)>=2 else None
    if question_type=='true_false':return labels[0] if list(states)==['A','B'] and len(labels)==1 else None
    return None
