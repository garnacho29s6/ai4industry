"""Adaptive, bounded shadow compiler, no GPU or baseline answer mutation.
All automatic-answer promotion is outside this module; unsupported returns advisory abstain.
"""
import time,os
from fractions import Fraction as F
from .recognition import compile_natural,compile_prose,compile_graph,retrieve,SPECS
from .matching import match
from .semantic import compile_semantic,EXTRA_TARGETS,EXTRA_ROLES,PROTOCOL,SPECS as SEMANTIC_SPECS
from .scopes import compile_scoped
from .symbolic import inverse,compiled
from .units import base_unit,pint_registry
from .graph import OPERATIONS
from ..bridge import timing_probe,source_state,load
from .registry import reference as run
from ..typed_routes import probe as explicit_probe
from canonical_v2253 import strip_metadata

BUDGET_MS=100

def warmup():
    from .recognition import index
    from .knowledge import evidence_index
    from .contract import verify
    verify();index();evidence_index();compiled();pint_registry();load('formula_registry.json')
    from .semantic import warmup_grammar
    from .scopes import patterns
    warmup_grammar();patterns()
    warmup_q = {"question":"Tốc độ bit 500 kbit/s. Tính chu kỳ bit?","question_type":"single_choice","options":{"A":"2 μs","B":"4 μs","C":"6 μs","D":"8 μs"}}
    for _ in range(3):
        probe(warmup_q,budget_ms=200)

    return {'formula_registry':len(load('formula_registry.json')),'natural_families':len(SEMANTIC_SPECS)-1,'natural_graph_templates':1,'symbolic_families':len(compiled()),'pint':pint_registry() is not None}

def _execute(ir):
    from .constraints import State
    from .registry import gate
    if ir.formula_id=='frame_plus_propagation':
        from .graph import Node,Value,execute
        nodes=[Node(id='tx',formula_id='frame_time',inputs={k:k for k in ('payload','overhead','rate')},output_semantic='time',entity=ir.entity),Node(id='prop',formula_id='prop_delay',inputs={k:k for k in ('length','speed')},output_semantic='time',entity=ir.entity),Node(id='total',formula_id='total_delay',inputs={'frame_time':'tx','propagation':'prop','other_delay':'other_delay'},output_semantic='time',entity=ir.entity)]
        vals={s.role:Value(value=s.value,semantic=s.semantic,entity=s.entity) for s in ir.slots}
        states={(ir.entity,c.condition):State(c.state) for c in ir.conditions}
        val,trace=execute(nodes,vals,'total',states,budget_ms=50)
        return val.value,val.semantic,[x['source'] for x in trace],not all(x['exact'] for x in trace)
    if ir.formula_id in PROTOCOL:
        from .contract import evaluate,records
        spec=records('formulas')[ir.formula_id]; args={}
        for x in ir.slots:
            n=F(x.value);port=spec['inputs'][x.role]
            if port['datatype']=='integer':
                if n.denominator!=1:raise ValueError('noninteger protocol field')
                args[x.role]=int(n)
            elif port['datatype']=='quantity':args[x.role]=[n,x.unit]
            else:raise ValueError('unsupported protocol field')
        if ir.formula_id=='modbus_rtu_bytes' and args['data_bytes']>252:raise ValueError('RTU frame size')
        if ir.formula_id=='uart_length' and not (args['start']==1 and 5<=args['data']<=9 and args['parity'] in (0,1) and args['stop'] in (1,2)):raise ValueError('UART framing outside supported domain')
        r=evaluate(ir.formula_id,args,{c.condition:State(c.state) for c in ir.conditions},ir.entity)
        sem=PROTOCOL[ir.formula_id][0]
        if r['unit'] not in (base_unit(sem),'count' if sem=='count' else ''):raise ValueError('protocol output mismatch')
        if r['exact_fraction'] is None:raise ValueError('nonexact protocol output')
        return r['exact_fraction'],sem,r['evidence'],False
    required=('applicability',) if SPECS[ir.formula_id][3] else ()
    if gate(required,{c.condition:State(c.state) for c in ir.conditions})!=State.PASS:raise ValueError('unknown applicability')
    if ir.route=='inverse':
        v=inverse(ir.formula_id,ir.target,{s.role:F(s.value) for s in ir.slots})
        return v['value'],('symbol_bits' if ir.formula_id=='bit_rate' and ir.target=='bits_per_symbol' else v['semantic']),v['forward']['evidence'],False
    args={s.role:int(F(s.value)) if s.semantic=='count' else [F(s.value),s.unit] for s in ir.slots}
    if any(s.semantic=='information' and (F(s.value)<0 or F(s.value).denominator!=1) for s in ir.slots):raise ValueError('invalid information quantity')
    if ir.formula_id=='frame_time' and sum(x[0] for k,x in args.items() if k in ('payload','overhead'))<=0:raise ValueError('empty frame')
    if ir.formula_id=='prop_delay' and not 0<args['speed'][0]<=300000000:raise ValueError('propagation speed')
    r=run(ir.formula_id,args)
    if type(r['value']) not in (int,float):raise ValueError('non-scalar result')
    sem=OPERATIONS[ir.formula_id][1]
    if r['unit']!=base_unit(sem):raise ValueError('output unit mismatch')
    if ir.formula_id=='prop_dielectric':
        from math import isqrt
        e=F(args['epsilon'][0]);a,b=isqrt(e.numerator),isqrt(e.denominator)
        if a*a==e.numerator and b*b==e.denominator:
            exact=F(args['length'][0])*F(a,b)/300000000
            if abs(float(exact)-r['value'])<=max(1e-15,abs(float(exact))*1e-12):return str(exact),sem,r['evidence'],False
    # Exact powers of two permit an exact logarithm, independently cross-check reference.
    if ir.formula_id in ('nyquist','shannon'):
        levels=F(args['levels']) if ir.formula_id=='nyquist' else F(args['snr_linear'][0])+1
        if levels.denominator==1 and levels>0 and (int(levels)&(int(levels)-1))==0:
            exact=F(args['bandwidth'][0])*(int(levels).bit_length()-1)*(2 if ir.formula_id=='nyquist' else 1)
            if abs(float(exact)-r['value'])<=max(1e-12,abs(float(exact))*1e-12):return str(exact),sem,r['evidence'],False
    return r['exact_fraction'] or str(r['value']),sem,r['evidence'],r['exact_fraction'] is None and type(r['value']) is float

def probe(q,binding=None,diagnostic=False,budget_ms=BUDGET_MS):
    start=time.monotonic();deadline=start+min(max(budget_ms,1),200)/1000
    report={'mode':'shadow','automatic_answer_allowed':False,'status':'abstain'}
    try:
        if q.get('description') or q.get('question_type')!='single_choice' or len(q['question'])>1500:return {**report,'reason':'unsupported shape'}
        stem=strip_metadata(q['question'],q['question_type']);view={**q,'question':stem}
        # Diagnostic metadata ranking does not gate known full-consumption routes.
        ir=compile_natural(stem) or compile_prose(stem) or compile_semantic(stem) or compile_scoped(stem)
        if ir is not None:
            if time.monotonic()>deadline:raise TimeoutError('recognition budget')
            val,sem,source,approx=_execute(ir)
            from .recognition import ROLES
            prefixes=PROTOCOL[ir.formula_id][2] if ir.formula_id in PROTOCOL else (*SEMANTIC_SPECS[ir.formula_id][2],*EXTRA_TARGETS.get(ir.formula_id,())) if ir.route!='inverse' else (*ROLES[ir.target][1],*EXTRA_ROLES.get(ir.target,()))
            report.update(ir=ir.model_dump(),formula_id=ir.formula_id,value=val,semantic=sem,source=source,span_view='canonical_matching_text',execution_backend='v31_reference_ast' if ir.formula_id in PROTOCOL else 'bounded_dag' if ir.route=='graph' else 'reference_or_inverse')
            # irrational answers may be advisory but cannot produce a label without an explicit rounding policy.
            report['matching']=match(val,sem,q['options'],approximate=approx,prefixes=prefixes)
        elif time.monotonic()>deadline:raise TimeoutError('recognition budget')
        elif (graph:=compile_graph(stem)) is not None:
            from .graph import execute
            ir,nodes,values,conditions=graph
            val,trace=execute(nodes,values,'total',conditions,budget_ms=max(1,int((deadline-time.monotonic())*1000)))
            report.update(ir=ir.model_dump(),formula_id=ir.formula_id,value=val.value,semantic=val.semantic,source=[x['source'] for x in trace],steps=trace)
            report['matching']=match(val.value,val.semantic,q['options'],approximate=not all(x['exact'] for x in trace))
        else:
            # Reuse full-consumption timing grammar and explicit 82-ID routes, no duplicated code.
            t=timing_probe(view)
            if t:
                report.update(formula_id=t['candidate_id'],typed_inputs=t['typed_inputs'],slot_spans=t['slot_spans'],source=t['source'],value=t['exact_fraction'],semantic='time')
                report['matching']=match(t['exact_fraction'],'time',q['options'],prefixes=SPECS['frame_time'][2]+SPECS['total_delay'][2])
            elif stem.startswith(('Theo mã công thức ','Theo ','Áp dụng ')):
                e=explicit_probe(view)
                if e:report.update(formula_id=e['candidate_id'],explicit_reference=e,reason='explicit reference only; conditions unverified')
        if diagnostic and time.monotonic()<deadline:report['retrieval']=retrieve(stem)
        if 'formula_id' in report and time.monotonic()<deadline:
            from .contract import audit_ir
            report['contract_v31']=audit_ir(report)
            if report['contract_v31'].get('review_gated') or report['contract_v31'].get('status')=='FAIL':
                if report.get('matching',{}).get('status')=='candidate':report['matching']={'status':'unknown','reason':'contract review gate or typed mismatch'}
        if 'formula_id' in report:
            report['status']='advisory';src=report.get('source')
            if binding and isinstance(src,dict):report['binding']=source_state(src,binding)
            elif binding and isinstance(src,list):report['binding']=[source_state(x,binding) for x in src]
        else:report['reason']='no fully bound route'
        if time.monotonic()>deadline:return {'mode':'shadow','automatic_answer_allowed':False,'status':'abstain','reason':'budget exceeded','latency_ms':round((time.monotonic()-start)*1000,3)}
    except Exception as e:report={'mode':'shadow','automatic_answer_allowed':False,'status':'abstain','reason':type(e).__name__}
    report['latency_ms']=round((time.monotonic()-start)*1000,3);return report

def from_raw(raw,binding,baseline):
    # Keep default off until explicit runtime QA; shadow only on fallback unless compare_all selected.
    mode=os.environ.get('AI4I_V226_MODE','off')
    if mode not in ('shadow','compare_all') or len(raw)>4096:return None
    if mode=='shadow' and baseline.get('method')=='calculation':return None
    from sample_parser import split_sample
    item=split_sample(raw)
    if item is None:return None
    kind,stem,opts=item
    return probe({'question':stem,'question_type':kind[1],'options':opts},binding,diagnostic=(mode=='compare_all'))
