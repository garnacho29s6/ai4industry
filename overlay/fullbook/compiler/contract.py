"""v3.1 additive contract, typed advisory calls only; no answer authorization.
Scope/conditions supplied by a validated caller, never inferred from registry aliases.
"""
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as F
import json,hashlib,time,math
import networkx as nx
from pydantic import Field
from .ir import Strict
from .constraints import State,all_of
from ..contract_reference import records,normalize,sympy_ast,evaluate as reference_evaluate,inverse as reference_inverse
from ..bridge import SOURCE_HASH,blocks
P=Path(__file__).resolve().parents[1]/'v226'

@lru_cache(maxsize=1)
def verify():
    m=json.loads((P/'core_contract_manifest.json').read_text())
    if m['source_pdf_sha256']!=SOURCE_HASH or m['schema_version']!='3.1.0':raise ValueError('contract identity')
    for name,h in m['files'].items():
        p=(P/name).resolve()
        if not p.is_relative_to(P) or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('contract checksum '+name)
        if p.suffix=='.json' and not name.startswith('schemas/'):
            data=json.loads(p.read_text());
            if data.get('schema_version')!='3.1.0':raise ValueError('contract version '+name)
    from .registry import ids
    if set(records('formulas'))!=set(ids()) or len(records('retrieval'))!=82:raise ValueError('formula IDs')
    for kind in ('formulas','constraints','relationships','facts','table_cells'):
        for row in records(kind).values():
            if row.get('automatic_answer_allowed') is not False:raise ValueError('authorization '+kind)
    return {'schema_version':'3.1.0','files':len(m['files']),'formulas':len(records('formulas')),'constraints':len(records('constraints'))}

@lru_cache(maxsize=1)
def review_gates():
    return frozenset(json.loads((P/'activation_policy.json').read_text())['formula_review_gate'])

@lru_cache(maxsize=1)
def aliases():
    verify()
    return {k:tuple(x for xs in r['positive_aliases'].values() for x in xs) for k,r in records('retrieval').items()}

class BoundValue(Strict):
    value:str=Field(min_length=1,max_length=80)
    kind:str
    unit:str|None
    scope:str=Field(min_length=1,max_length=80)
    evidence:str=Field(min_length=1,max_length=300)
    exact:bool=True

# A deliberately small trusted AST evaluator. Domain validated by reference first;
# do not evaluate arbitrary text or unbounded exponents.
def _budget(node,values,depth=0):
    if depth>40:raise ValueError('AST depth')
    for a in node.get('args',[]):_budget(a,values,depth+1)
    if node.get('op')=='pow':
        e=sympy_ast(node['args'][1],values)
        if e.is_real is not True or e.is_finite is not True or abs(float(e))>1024:raise ValueError('exponent bound')

def _numeric(x):
    if type(x) not in (int,float,F) or not math.isfinite(x):raise ValueError('finite scalar required')
    y=F(str(x))
    if abs(y)>10**25 or y.denominator>10**25:raise ValueError('numeric budget')
    return y

def _bounded(values):
    for v in values.values():
        if isinstance(v,(tuple,list)) and len(v)==2 and isinstance(v[1],str) and type(v[0]) in (int,float,F):_numeric(v[0])
        elif type(v) in (int,float,F):_numeric(v)
        elif isinstance(v,(list,tuple,str)) and len(v)>4096:raise ValueError('input size')

def _gate(required,conditions):
    return all_of(conditions.get(k,State.UNKNOWN) for k in required)

def evaluate(fid,values,conditions,scope,*,crosscheck=True):
    verify();r=records('formulas')[fid];_bounded(values)
    if not scope or _gate(r['constraint_ids'],conditions)!=State.PASS:raise ValueError('unverified applicability')
    if fid in review_gates():raise ValueError('review gated formula')
    typed,canonical=normalize(fid,values)
    for v in canonical.values():
        if type(v) in (int,float,F):_numeric(v)
    result=reference_evaluate(fid,values)
    if result['unit']!=r['output']['unit']:raise ValueError('reference output unit mismatch')
    ast=r.get('expression_ast');checked=False;exact=result.get('exact_fraction')
    if type(result['value']) is int:exact=str(result['value'])
    if ast is not None and crosscheck:
        import sympy as s
        vs={k:s.Rational(str(v)) for k,v in canonical.items() if type(v) in (int,float,F)}
        if set(vs)!=set(canonical):raise ValueError('non-numeric AST slot')
        for predicate in r['domain_predicates']:
            _budget(predicate,vs)
            if sympy_ast(predicate,vs)!=s.true:raise ValueError('domain predicate failed')
        _budget(ast,vs); val=sympy_ast(ast,vs)
        if r['output']['datatype']=='boolean':
            if val not in (s.true,s.false) or bool(val)!=result['value']:raise ValueError('AST disagreement')
        elif result['exact_fraction'] is not None:
            if val!=s.Rational(result['exact_fraction']):raise ValueError('AST disagreement')
        elif val.is_real is not True or val.is_finite is not True or not math.isclose(float(val),float(result['value']),rel_tol=1e-12,abs_tol=1e-15):raise ValueError('AST disagreement')
        checked=True
        if r['output']['datatype']=='numeric' and val.is_Rational is True:exact=str(val)
    return {**result,'exact_fraction':exact,'scope':scope,'quantity_kind':r['output']['quantity_kind'],'ast_crosschecked':checked,'automatic_answer_allowed':False}

def inverse(fid,target,values,result,conditions,scope):
    verify();r=records('formulas')[fid];_bounded(values);_numeric(result)
    if fid in review_gates() or not scope or _gate(r['constraint_ids'],conditions)!=State.PASS:raise ValueError('unverified inverse applicability')
    recovered=reference_inverse(fid,target,values,result)
    evaluate(fid,{**values,target:recovered},conditions,scope)
    return recovered

def execute_plan(plan_id,inputs,conditions,scope,budget_ms=100):
    """Typed caller API; exact canonical graph ports, explicit evidence, no auto joins."""
    verify()
    if plan_id in ('mbp_power_and_length','bus_polling_deadline'):
        from .typed_graphs import execute
        return execute(plan_id,inputs,conditions,scope,budget_ms)
    p=records('graph_plans')[plan_id];deadline=time.monotonic()+min(max(1,budget_ms),200)/1000
    if set(inputs)!=set(p['external_slots']) or not scope:raise ValueError('graph external slots')
    if _gate(p['conditions'],conditions)!=State.PASS:raise ValueError('graph conditions')
    nodes={n['id']:n for n in p['nodes']};g=nx.DiGraph();g.add_nodes_from(nodes)
    edges={}
    for e in p['edges']:
        key=(e['target_node'],e['target_slot'])
        if key in edges:raise ValueError('duplicate graph edge')
        edges[key]=e;g.add_edge(e['source_node'],e['target_node'])
    if len(nodes)>12 or set(g)!=set(nodes) or not nx.is_directed_acyclic_graph(g) or nx.dag_longest_path_length(g)>6:raise ValueError('graph bounds')
    for k,v in inputs.items():
        spec=p['external_slots'][k]
        if not isinstance(v,BoundValue) or v.scope!=scope or v.kind!=spec['quantity_kind'] or v.unit!=spec['unit']:raise ValueError('graph input type/scope')
        _numeric(F(v.value))
        if k=='explicit_zero_overhead' and F(v.value)!=0:raise ValueError('explicit zero required')
        if k=='explicit_preamble_or_zero' and F(v.value) not in (0,64):raise ValueError('preamble/SFD scope')
    vals={};trace=[]
    for name in nx.topological_sort(g):
        if time.monotonic()>deadline:raise TimeoutError('graph budget')
        n=nodes[name];fid=n['formula_id'];args={};bound={};ports={s['slot']:s for s in n['input_slots']}
        if _gate(n['conditions'],conditions)!=State.PASS:raise ValueError('node conditions')
        for k,ref in n['bindings'].items():
            port=ports[k]
            if ref.startswith('external:'):v=inputs[ref.split(':',1)[1]]
            else:
                src,field=ref.split('.');e=edges[(name,k)];v=vals[src]
                if field!='result' or e['source_node']!=src or e['source_kind']!=v.kind or e['target_kind']!=port['quantity_kind']:raise ValueError('graph edge mismatch')
                adapter=e['adapter_id']
                if adapter=='identity_exact_kind':
                    if v.kind!=port['quantity_kind']:raise ValueError('identity semantic mismatch')
                elif adapter in ('byte_count_to_bits','bit_count_to_bits'):
                    if conditions.get(adapter)!=State.PASS:raise ValueError('adapter conditions')
                    v=BoundValue(value=str(F(v.value)*(8 if adapter=='byte_count_to_bits' else 1)),kind='bits',unit='bit',scope=scope,evidence=v.evidence,exact=v.exact)
                else:raise ValueError('unsupported adapter')
            if v.kind!=port['quantity_kind'] or v.scope!=scope or not v.exact:raise ValueError('graph port mismatch or approximate intermediate')
            bound[k]=v
            if fid:
                spec=records('formulas')[fid]['inputs'][k];x=F(v.value)
                if spec['datatype']=='integer':
                    if x.denominator!=1:raise ValueError('integer port')
                    args[k]=int(x)
                elif spec['datatype']=='quantity':
                    if v.unit!=spec['canonical_unit']:raise ValueError('graph unit mismatch')
                    args[k]=[x,v.unit]
                else:raise ValueError('unsupported graph port datatype')
        if fid:
            r=evaluate(fid,args,conditions,scope);x=r['exact_fraction'] or str(r['value']);kind=r['quantity_kind'];unit=r['unit'];exact=r['exact_fraction'] is not None
        elif n.get('operation_id')=='bytes_and_uart_bits' and conditions.get('bytes_and_uart_bits')==State.PASS:
            x=str(F(bound['byte_count'].value)*F(bound['bits_per_character'].value));kind='bits';unit='bit';exact=True
        else:raise ValueError('pending custom graph operation')
        vals[name]=BoundValue(value=str(x),kind=kind,unit=unit,scope=scope,evidence='graph:'+name,exact=exact)
        trace.append({'node':name,'formula_id':fid,'value':str(x),'source':n.get('source')})
    if time.monotonic()>deadline:raise TimeoutError('graph budget')
    return {'outputs':{k:vals[k].model_dump() for k in p['output_nodes']},'trace':trace,'automatic_answer_allowed':False}

def audit_ir(report):
    """Check typed IR and recognized condition evidence. Advisory only; authorization
    requires guarded execution, reference/AST agreement, and runtime source binding.
    """
    fid=report['formula_id']; r=records('formulas').get(fid)
    if r is None:return {'status':'UNKNOWN','reason':'graph or legacy route','automatic_answer_allowed':False}
    ir=report.get('ir') or {}; slots={s['role']:s for s in ir.get('slots',[])}
    states={k:'UNKNOWN' for k in r['constraint_ids']}
    expected=set(r['inputs']); actual=set(slots)
    if ir.get('route')=='inverse':return {'status':'UNKNOWN','reason':'inverse binding needs explicit result role','constraints':states,'automatic_answer_allowed':False}
    mismatches=[]
    if slots:
        if actual!=expected:mismatches.append('slots')
        for k,s in slots.items():
            if k not in r['inputs']:continue
            spec=r['inputs'][k]
            if spec['datatype']=='quantity' and s['unit']!=spec['canonical_unit']:mismatches.append(k)
            if spec['quantity_kind']=='symbol_rate' and s['text'].strip().endswith(('Hz','kHz','MHz')):mismatches.append(k+': clock is not baud')
    if slots and not mismatches and ir.get('route')=='natural':
        # Reconstruct the internal, source-bound IR; do not promote free-text
        # assertions or unverified external model outputs to PASS.
        try:
            from .guarded import proof, FAMILIES
            from .ir import ReasoningIR
            if fid in FAMILIES:
                bound=ReasoningIR.model_validate_json(json.dumps(ir,ensure_ascii=False))
                states.update({k:v.value for k,v in proof(bound).items() if k in states})
        except (ValueError,TypeError,KeyError):pass
    status='FAIL' if mismatches else 'PASS' if states and all(v=='PASS' for v in states.values()) else 'UNKNOWN'
    return {'status':status,'reason':'source-bound condition mapping; advisory only' if status=='PASS' else 'unproved conditions or typed mismatch','constraints':states,'mismatches':mismatches,'review_gated':fid in review_gates(),'automatic_answer_allowed':False}

def check_constraint(cid,scope,value,conditions):
    """Exact typed comparison / scoped assertion, caller evidence required.
    False prerequisite is not a false conclusion. Domain ASTs handled by evaluate().
    """
    r=records('constraints').get(cid)
    def out(state,reason):return {'status':state.value,'reason':reason,'source':r.get('source') if r else None,'automatic_answer_allowed':False,'semantic_truth_verified':False}
    if r is None or scope!=r['scope']:return out(State.UNKNOWN,'unbound scope')
    if not isinstance(conditions,dict):return out(State.FAIL,'condition mapping')
    for p in r.get('prerequisites',[]):
        if not isinstance(p,dict) or conditions.get(p.get('predicate')) is not p.get('expected'):return out(State.UNKNOWN,'prerequisite not established')
    if value is None:return out(State.UNKNOWN,'missing value')
    if r['kind']=='scoped_assertion':
        if type(value) is not bool:return out(State.FAIL,'boolean assertion required')
        return out(State.PASS if value is r['value'] else State.FAIL,'caller assertion only')
    if r['kind']!='typed_comparison':return out(State.UNKNOWN,'domain handled by typed execution')
    try:
        dim=r['legacy_dimension'];bounds=r['value'];op=r['operator']
        if dim=='enum':
            if not isinstance(value,str):raise ValueError('enum type')
            v=value; b=bounds
        elif dim=='int':
            if type(value) is not int:raise ValueError('integer type')
            v=value;b=bounds
        else:
            def convert(pair):
                if not isinstance(pair,(list,tuple)) or len(pair)!=2:raise ValueError('typed quantity')
                u=records('units')[pair[1]]
                if u['legacy_dimension']!=dim:raise ValueError('unit mismatch')
                return _numeric(pair[0])*F(u['scale_exact'])
            v=convert(value);b=[convert([n,r['unit']]) for n in bounds]
        ok={'between':lambda:b[0]<=v<=b[1],'eq':lambda:v==b[0],'ge':lambda:v>=b[0],'le':lambda:v<=b[0],'in':lambda:v in b}[op]()
        return out(State.PASS if ok else State.FAIL,'typed comparison')
    except (KeyError,TypeError,ValueError,OverflowError,ZeroDivisionError):return out(State.FAIL,'invalid value or unit')
