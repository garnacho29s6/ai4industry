"""Bounded retrieval and typed proof bridge, advisory only. No score grants proof.
Retrieval takes question/attribute text, never the expected answer. Models are optional adapters.
"""
import math,time
from collections import defaultdict
from .global296 import Index,fingerprint
from .verified297 import VerifiedKnowledge,key
from fullbook.compiler.constraints import State,negate
from fullbook.compiler.matching import verify_options

CATALOGUE_SHA='801b2d066b86c0babe95efbc303db359e1298d3dc7d51d66524bb7734ec35484'

def unique(*ranks,limit=64):
    out=[];seen=set()
    for rank in ranks:
        for rid,_ in rank:
            if rid not in seen:
                seen.add(rid);out.append(rid)
                if len(out)==limit:return out
    return out

class Hybrid:
    def __init__(self,cards):
        if fingerprint(cards)!=CATALOGUE_SHA:raise ValueError('catalogue identity')
        if any(c['automatic_answer_allowed'] is not False or not c['navigation_only'] for c in cards):raise ValueError('catalogue policy')
        self.index=Index(cards)
    def check_rank(self,rank,cap):
        if not isinstance(rank,(list,tuple)) or len(rank)>cap:raise ValueError('ranking cap')
        seen=set();out=[]
        for rid,s in rank:
            if rid in seen or rid not in self.index.by or isinstance(s,bool) or not math.isfinite(s):raise ValueError('invalid ranking')
            seen.add(rid);out.append((rid,float(s)))
        return out
    def candidates(self,lex,dense=(),rerank=None):
        lex=self.check_rank(lex,50);dense=self.check_rank(dense,50)
        rrf=self.index.fusion(lex,dense,k=24) if dense else lex[:24]
        graph=self.index.expand(rrf,lex,k=24)
        # No gold/threshold tuning. Query disagreement is only a compute routing signal.
        # Do not spend BGE if both independent lists agree on the first candidate.
        requested=bool(lex and dense and lex[0][0]!=dense[0][0] and len(graph)>=2)
        rank=graph;used=False
        if requested and rerank is not None:
            rr=self.check_rank(rerank(graph),24)
            if {i for i,_ in rr}!={i for i,_ in graph}:raise ValueError('rerank pool mismatch')
            # Preserve the RRF anchor; use rank fusion (not incomparable raw scores) for the remainder.
            anchor=graph[0][0];mixed=self.index.fusion(graph,rr,k=24)
            rank=[graph[0]]+[(i,s) for i,s in mixed if i!=anchor];used=True
        # Exact union guarantees E5 top-24 and graph top-24 survive. Up to 82 IDs.
        # This is a separate wider navigation pool, NOT Hit@24 or BGE work.
        pool=unique(rank,graph,rrf,dense[:24],lex[:10],limit=82)
        assert len(pool)<=82 and set(i for i,_ in dense[:24])<=set(pool)
        return {'ranked24':rank,'pool':pool,'rrf_graph':graph,'bge_requested':requested,'bge_used':used,'automatic_answer_allowed':False,'navigation_only':True}
    def retrieve(self,query,dense_fn=None,bge_fn=None):
        if type(query)is not str or not 0<len(query)<=1500:raise ValueError('query')
        lex=self.index.lexical(query);dense=dense_fn(query) if dense_fn else []
        return self.candidates(lex,dense,(lambda pool:bge_fn(query,[self.index.cards[self.index.by[i]] for i,_ in pool])) if bge_fn else None)

class ProofBridge:
    def __init__(self,v=None):self.v=v or VerifiedKnowledge()
    def plan(self,claims,binding,pool=None,kind='single_choice',negative=False,budget_ms=200):
        """Pool constrains navigation only; identity/conditions originate in independently compiled claims.
        binding is supplied by the trusted caller, not constructed from retrieved block IDs.
        pool=None is the deterministic direct path, not a retrieval experiment.
        """
        t=time.monotonic();out={'candidate':None,'checks':{},'matched_records':{},'reason':None,'automatic_answer_allowed':False,'route':'structured_direct' if pool is None else 'retrieval_verified'}
        try:
            if type(claims)is not dict or not 2<=len(claims)<=4 or list(claims)!=list('ABCD'[:len(claims)]) or kind not in ('single_choice','multi_answer') or type(negative)is not bool:raise ValueError('claim shape')
            if pool is not None and (len(pool)>82 or len(set(pool))!=len(pool)):raise ValueError('navigation pool')
            allowed=set(pool) if pool is not None else None
            for label,c in claims.items():
                es=self.v.index.get(key(c['entity'],c['attribute'],c['scope'],c['context']),[])
                if len(es)!=1:raise ValueError('unknown or ambiguous claim identity')
                e=es[0];rid=e['kind']+':'+e['id'];out['matched_records'][label]=rid
                if allowed is not None and rid not in allowed:raise ValueError('exact reviewed record absent from retrieval pool')
            # VerifiedKnowledge independently checks hashes, binding, types and all options.
            remaining=budget_ms-(time.monotonic()-t)*1000
            if remaining<=0:raise ValueError('budget')
            r=self.v.options(claims,binding,kind,negative,remaining)
            out.update(candidate=r['candidate'],checks=r['checks'],reason=None if r['candidate'] is not None else 'unproved or nonunique options')
        except (ValueError,TypeError,KeyError,AttributeError) as e:out['reason']=str(e)[:180]
        out['latency_ms']=(time.monotonic()-t)*1000
        if out['latency_ms']>=budget_ms:out.update(candidate=None,reason='budget')
        return out
