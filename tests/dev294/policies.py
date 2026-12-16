"""Recompute counterfactual policies on frozen full-pool scores. No model inference."""
import math
from linker import POLICIES
from ontology import verify_link
from fullbook.compiler.adaptive_semantic import nk

MODES=('lexical','bge','e5','agreement','cascade2','cascade3','guarded_cascade3','verified')

def get_rank(saved, prop, cards, allowed, key):
    row=saved[key].get(prop)
    if not row:raise ValueError('missing saved score group: '+key+' '+prop)
    vals=row['ranking']
    if set(vals)!=set(cards) or set(row['eligible'])!=set(allowed):raise ValueError('replay candidate drift')
    if any(type(v) not in (float,int) or not math.isfinite(v) for v in vals.values()):raise ValueError('invalid saved scores')
    if key=='e5' and any(not -1.001<=v<=1.001 for v in vals.values()):raise ValueError('invalid cosine')
    if key=='lexical' and any(not 0<=v<=1 for v in vals.values()):raise ValueError('invalid lexical')
    return vals

def ranked(vals,allowed,key):
    seq=sorted(vals.items(),key=lambda x:(-x[1],nk(x[0])))
    top,value=seq[0];margin=value-seq[1][1] if len(seq)>1 else None
    floor,gap=POLICIES[key]
    accept=top if margin is not None and top in allowed and value>=floor and margin>=gap else None
    return {'top':top,'accepted':accept,'score':value,'margin':margin,'ranking':dict(seq),'eligible':sorted(allowed),'replayed':True}

def policy(mode,saved):
    if mode not in MODES:raise ValueError('unknown policy')
    def choose(prop,cards,allowed):
        if mode=='verified':
            v=verify_link(prop,allowed)
            return {'top':v['accepted'],'accepted':v['accepted'],'score':None,'margin':None,'ranking':{},'eligible':sorted(allowed),'verification':v,'replayed':False}
        if mode in POLICIES:
            return ranked(get_rank(saved,prop,cards,allowed,mode),allowed,mode)
        b=ranked(get_rank(saved,prop,cards,allowed,'bge'),allowed,'bge')
        e=ranked(get_rank(saved,prop,cards,allowed,'e5'),allowed,'e5')
        if mode=='agreement':
            accepted=b['accepted'] if b['accepted']==e['accepted'] else None
            return {**b,'accepted':accepted,'e5':e,'policy':mode}
        k=int(mode[-1]);shortlist=list(e['ranking'])[:k]
        # Simulates E5 top-k and BGE scoring only those candidates. This can hide
        # hard negatives; compare with global rank as a separate diagnostic.
        sub=ranked({a:b['ranking'][a] for a in shortlist},allowed,'bge')
        result={**sub,'e5':e,'shortlist':shortlist,'full_bge_top':b['top'],
                'full_bge_accepted':b['accepted'],'policy':mode}
        if mode=='guarded_cascade3':
            v=verify_link(prop,allowed)
            result['verification']=v
            result['ranker_accepted_before_verification']=result['accepted']
            if v['accepted']!=result['accepted']:result['accepted']=None
        return result
    return choose
