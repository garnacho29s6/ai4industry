"""DEV2.9.4 offline evaluator. Derived from DEV2.9 linker.evaluate; no service import.
Policies may replay saved scores, but only a bounded verified link is trusted in
verified mode. No numeric facts or gold labels passed to the linking policy.
"""
import time
from fullbook.compiler import adaptive_semantic as base
from fullbook.compiler.semantic_evidence import route
from fullbook.compiler.constraints import State,negate
from fullbook.compiler.matching import verify_options
from sample_parser import split_sample
from linker import cards_for

def evaluate(raw,binding,engine,policy,key,budget_s=4.5):
    t=time.monotonic();deadline=t+budget_s
    out={'candidate':None,'status':'abstain','selection':'none','automatic_answer_allowed':False,'rankings':{},'model_calls':0,'pairs':0,'live_inference':False,'replayed_rank_groups':0,'checks':{},'latency_ms':0}
    try:
        # Exactly the existing production-adjacent advisory parser and exact CPU path.
        r=base.run(raw,binding,engine=engine,budget_s=max(0,deadline-time.monotonic()))
        out['base_reason']=r.get('reason');out['plan_count']=r.get('plan_count',0)
        if r.get('reason')!='neural selection unavailable':
            out.update({k:r[k] for k in ('candidate','status','selection','checks','selected_interpretation','selected_evidence_routes','reason') if k in r})
            return out
        (_,kind),stem,opts=split_sample(raw);entity,negative,frags=base.parse_intent(stem,engine.kb)
        per={k:base.plans_for(engine,entity,v,frags) for k,v in opts.items()}
        if not all(per.values()):out['reason']='missing plan';return out
        # Require source binding before asking model to link. Do not use proof truth to rank.
        refs=route(engine,per,binding,deadline)
        if not all(refs.get(k) for k in opts):out['reason']='missing bound source';return out
        cards=cards_for(engine,entity)
        if not cards:out['reason']='unavailable contrast set';return out
        chosen={};groups={}
        for label,ps in per.items():groups.setdefault(base.nk(ps[0].property_quote),[]).append((label,ps))
        if len(groups)>3:out['reason']='property budget';return out
        for prop,entries in groups.items():
            if time.monotonic()>=deadline:out['reason']='budget';return out
            # Same phrase must resolve identically in every option, regardless of quantity.
            common=set.intersection(*[{(p.q.attribute,p.q.scope) for p in ps} for _,ps in entries])
            if not common:out['reason']='inconsistent property links';return out
            exact=all(all(p.exact for p in ps) for _,ps in entries)
            if exact:
                if len(common)!=1:out['reason']='ambiguous exact scope';return out
                selected=next(iter(common))
            else:
                if any(any(p.exact for p in ps) for _,ps in entries):out['reason']='mixed link mode';return out
                allowed={a for a,s in common}
                rr=policy(prop,cards,allowed);out['rankings'][prop]=rr
                out['replayed_rank_groups']+=int(rr.get('replayed',False))
                eligible=[x for x in common if x[0]==rr['accepted']]
                if len(eligible)!=1:out['reason']='uncertain attribute or scope';return out
                selected=eligible[0]
            for label,ps in entries:
                matches=[p for p in ps if (p.q.attribute,p.q.scope)==selected]
                if len(matches)!=1:out['reason']='ambiguous plan';return out
                chosen[label]=matches[0]
        if time.monotonic()>=deadline:out['reason']='budget';return out
        out['selection']='verified_cpu' if key=='verified' else 'replay_'+key;out['selected_interpretation']={k:chosen[k].public() for k in opts}
        out['selected_evidence_routes']=route(engine,{k:[chosen[k]] for k in opts},binding,deadline)
        if not all(out['selected_evidence_routes'].get(k) for k in opts):out['reason']='missing selected source';return out
        for k in opts:
            p=chosen[k];out['checks'][k]=engine.evaluate(p.q,binding,p.states(),min(deadline,time.monotonic()+.08))
        states={k:State(v['state']) for k,v in out['checks'].items()}
        if negative:states={k:negate(v) for k,v in states.items()}
        c=verify_options(states,kind)
        if c is not None:out.update(candidate=c,status='candidate')
        else:out['reason']='incomplete symbolic proof'
    except Exception as exc:
        out.update(candidate=None,status='abstain',error=type(exc).__name__+': '+str(exc)[:300])
    finally:
        out['latency_ms']=(time.monotonic()-t)*1000
        if time.monotonic()>=deadline:out.update(candidate=None,status='abstain',reason='budget')
    return out
