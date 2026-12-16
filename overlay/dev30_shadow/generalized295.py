"""Additive source-only generalized planner. No model calls and no production hook.
Link attributes before reading quantities; require explicit scope and conditions,
complete eligible groups and full option proofs. Unknown -> abstain.
"""
import re,time
from collections import defaultdict
from sample_parser import split_sample
from fullbook.compiler import adaptive_semantic as base
from fullbook.compiler.universal_ir import Quantity,NumericClaim
from fullbook.compiler.universal_knowledge import eligible
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.semantic_evidence import route
from fullbook.compiler.constraints import State,negate
from fullbook.compiler.matching import verify_options
from .ontology295 import Catalogue,TYPES,DIMENSIONS

# Full-fragment language translations only. Scope strings are existing KB IDs;
# conditions do not become true unless the original fragment is explicitly present.
CONTEXT={
 'mạng rs-485 theo giáo trình':'book_rs485_network',
 'phạm vi toàn mạng':'PROFIBUS RS-485 network',
 'modbus rtu theo giáo trình':'book_rtu',
 'tính theo thời gian một ký tự':'char_time_ratio',
 'giữa hai khung':'Modbus RTU interframe',
 'bên trong khung':'Modbus RTU intraframe',
}

def scoped(engine,catalogue,entity,prop,frags,binding,deadline):
    links,reason=catalogue.link(entity,prop)
    if not links:return [],reason
    contexts=tuple(CONTEXT.get(base.nk(x),x) for x in frags)
    # All candidates, including non-proof groups, remain in scope selection.
    # Never use the proposed number or its unit to resolve semantic ambiguity.
    matching=[]
    for attr,mode in links:
        for scope in engine.kb.scopes(entity,attr):
            if time.monotonic()>=deadline:return [],'budget'
            rs=engine.kb.properties[(entity,attr,scope)]
            c=base.context_for(rs,scope,contexts)
            if c is not None:matching.append((attr,scope,mode,c[0],rs))
    if len(matching)!=1:return [],'missing or ambiguous scope/conditions'
    attr,scope,mode,conds,rs=matching[0]
    if any(r.quantity is None or not eligible(r,binding) for r in rs):return [],'incomplete or unbound source group'
    dim=DIMENSIONS[TYPES[attr][0]]
    if any((r.quantity[0].semantic if r.relation=='range' else r.quantity.semantic)!=dim for r in rs):return [],'dimension mismatch in knowledge'
    if len({(r.conditions,r.exceptions) for r in rs})!=1:return [],'different source conditions'
    return [(attr,scope,mode,conds,dim)],None

def evaluate(raw,binding,engine=None,catalogue=None,budget_s=1.0):
    t=time.monotonic();deadline=t+budget_s
    out={'candidate':None,'status':'abstain','selection':'none','automatic_answer_allowed':False,'live_inference':False,'model_calls':0,'checks':{},'selected_interpretation':{},'selected_evidence_routes':{},'link_audit':{}}
    try:
        if not isinstance(raw,str) or len(raw)>2400 or time.monotonic()>=deadline:out['reason']='budget or input size';return out
        item=split_sample(raw)
        if not item:out['reason']='unsupported format';return out
        (_,kind),stem,opts=item
        if kind not in ('single_choice','multi_answer') or not 2<=len(opts)<=6 or len(stem)>700 or any(len(v)>250 for v in opts.values()) or len(set(map(base.nk,opts.values())))!=len(opts) or re.search(r'\b(?:hình|sơ đồ|đồ thị|ảnh)\b',stem,re.I):out['reason']='unsupported question shape';return out
        eng=engine or Engine();cat=catalogue or Catalogue(eng.kb)
        if cat.kb is not eng.kb:out['reason']='catalogue mismatch';return out
        intent=base.parse_intent(stem,eng.kb)
        if not intent:out['reason']='unsupported intent';return out
        entity,negative,frags=intent;out['entity']=entity
        parsed={k:base.split_numeric(v) for k,v in opts.items()}
        if not all(parsed.values()):out['reason']='unsupported numeric claim';return out
        groups=defaultdict(list)
        for k,p in parsed.items():groups[base.nk(p[0])].append(k)
        if len(groups)>6:out['reason']='property budget';return out
        chosen={}
        for prop,labels in groups.items():
            if time.monotonic()>=deadline:out['reason']='budget';return out
            links,reason=scoped(eng,cat,entity,parsed[labels[0]][0],frags,binding,deadline)
            out['link_audit'][prop]={'attribute_candidates':cat.link(entity,parsed[labels[0]][0])[0],'reason':reason,'selected':links[0][:3] if links else None}
            if len(links)!=1:out['reason']=reason;return out
            attr,scope,mode,conds,dim=links[0]
            for k in labels:
                phrase,op,vals,quote=parsed[k]
                try:
                    quantities=tuple(Quantity.read(v,dim) for v in vals)
                    if dim in ('count','information') and any(v.value.denominator!=1 or v.value<0 for v in quantities):raise ValueError('negative or fractional discrete quantity')
                    q=NumericClaim(entity,attr,scope,op,quantities if op=='range' else quantities[0])
                except (ValueError,TypeError,ArithmeticError,KeyError):out['reason']='invalid quantity or dimension';return out
                chosen[k]=base.Plan(q,tuple(sorted(conds.items())),frags,phrase,quote,vals,True,mode)
        if time.monotonic()>=deadline:out['reason']='budget';return out
        out['selected_interpretation']={k:chosen[k].public() for k in opts}
        routes=route(eng,{k:[chosen[k]] for k in opts},binding,deadline)
        out['selected_evidence_routes']=routes
        if not all(routes.get(k) for k in opts):out['reason']='missing bound evidence route';return out
        for k in opts:
            p=chosen[k];out['checks'][k]=eng.evaluate(p.q,binding,p.states(),min(deadline,time.monotonic()+.08))
        states={k:State(v['state']) for k,v in out['checks'].items()}
        if negative:states={k:negate(s) for k,s in states.items()}
        answer=verify_options(states,kind)
        if answer is None:out['reason']='incomplete or nonunique option proof';return out
        if time.monotonic()<deadline:out.update(candidate=answer,status='candidate',selection='generalized_cpu',reason=None)
    except Exception as e:out.update(candidate=None,status='abstain',error=type(e).__name__+': '+str(e)[:200],reason='internal failure')
    finally:
        out['latency_ms']=(time.monotonic()-t)*1000
        if time.monotonic()>=deadline:out.update(candidate=None,status='abstain',reason='budget')
    return out
