"""Bounded DAG execution with explicit dataflow and verified typed inputs.
Existing graph plans reused for protocol-specific compositions; no arbitrary code.
"""
from fractions import Fraction as F
from dataclasses import dataclass
import time,re
import networkx as nx
from .registry import reference as run
from .units import base_unit,SEM
from .constraints import State
from .ir import Strict
from pydantic import Field

class Value(Strict):
    value:str
    semantic:str
    entity:str

class Node(Strict):
    id:str
    formula_id:str
    inputs:dict[str,str]
    output_semantic:str
    entity:str
    conditions:tuple[str,...]=()

# Explicitly reviewed forward relations. Additional registry records can still use old typed routes.
OPERATIONS={
 'frame_time':({'payload':'information','overhead':'information','rate':'bit_rate'},'time'),
 'prop_delay':({'length':'distance','speed':'speed'},'time'),
 'total_delay':({'frame_time':'time','propagation':'time','other_delay':'time'},'time'),
 'bit_time':({'rate':'bit_rate'},'time'),
 'bit_rate':({'baud':'symbol_rate','bits_per_symbol':'count'},'bit_rate'),
 'nyquist':({'bandwidth':'bandwidth','levels':'count'},'bit_rate'),
 'shannon':({'bandwidth':'bandwidth','snr_linear':'ratio'},'bit_rate'),
 'snr_db_to_linear':({'snr_db':'snr_db'},'ratio'),
 'prop_dielectric':({'length':'distance','epsilon':'ratio'},'time'),
 'ber':({'errors':'count','total_bits':'count'},'ratio'),
 'residual_error':({'undetected_frames':'count','total_frames':'count'},'ratio'),
 'mtbf':({'frame':'information','rate':'bit_rate','residual':'ratio'},'time'),
 'bus_utilization':({'useful_time':'time','total_time':'time'},'ratio'),
 'termination_current':({'voltage':'voltage','resistance':'resistance'},'current'),
}
REQUIRED={'frame_time':{'constant_rate','serialization_only'},'prop_delay':{'one_way'},'total_delay':{'same_path','sequential_delays','all_delays_explicit'},'bit_rate':{'constant_encoding'},'nyquist':{'noiseless'},'shannon':{'noisy','linear_power_ratio'},'snr_db_to_linear':{'power_ratio_db'},'prop_dielectric':{'relative_permittivity_model'},'mtbf':{'continuous_transmission'},'termination_current':{'ohmic'}}

def execute(nodes,initial,target,conditions,budget_ms=100):
    start=time.monotonic();end=start+min(max(budget_ms,1),100)/1000
    if not 1<=len(nodes)<=12 or len(initial)>24:raise ValueError('graph size')
    byid={n.id:n for n in nodes}
    if len(byid)!=len(nodes) or set(byid)&set(initial) or target not in byid:raise ValueError('graph IDs')
    g=nx.DiGraph();g.add_nodes_from(byid)
    for n in nodes:
        spec,out=OPERATIONS[n.formula_id]
        if set(n.inputs)!=set(spec) or n.output_semantic!=out:raise ValueError('graph signature')
        for ref in n.inputs.values():
            if ref in byid:g.add_edge(ref,n.id)
            elif ref not in initial:raise ValueError('missing graph input')
    if not nx.is_directed_acyclic_graph(g) or nx.dag_longest_path_length(g)>6 or set(nx.ancestors(g,target))|{target}!=set(byid):raise ValueError('cycle, unused node or excessive depth')
    used_initial={ref for n in nodes for ref in n.inputs.values() if ref in initial}
    if used_initial!=set(initial):raise ValueError('unused initial quantity')
    vals=dict(initial);trace=[]
    for name in nx.topological_sort(g):
        if time.monotonic()>end:raise TimeoutError('graph budget')
        n=byid[name]; spec,_=OPERATIONS[n.formula_id]
        required=REQUIRED.get(n.formula_id,set())|set(n.conditions)
        if any(conditions.get((n.entity,k))!=State.PASS for k in required):raise ValueError('condition unknown or failed')
        args={}
        for role,sem in spec.items():
            v=vals[n.inputs[role]]
            if v.semantic!=sem or v.entity!=n.entity:raise ValueError('scope or type mismatch')
            if not re.fullmatch(r'-?\d{1,40}(?:/\d{1,40})?(?:\.\d{1,40})?(?:[eE][+-]?\d{1,2})?',v.value):raise ValueError('invalid graph rational')
            x=F(v.value)
            if abs(x)>10**25 or x.denominator>10**25 or (sem=='count' and x.denominator!=1):raise ValueError('number budget')
            if sem=='information' and (x<0 or x.denominator!=1):raise ValueError('invalid information quantity')
            args[role]=int(x) if sem=='count' else [x,base_unit(sem)]
        if n.formula_id=='frame_time' and args['payload'][0]+args['overhead'][0]<=0:raise ValueError('empty frame')
        if n.formula_id=='prop_delay' and not 0<args['speed'][0]<=300000000:raise ValueError('propagation speed')
        r=run(n.formula_id,args)
        if r['unit']!=base_unit(n.output_semantic):raise ValueError('output unit mismatch')
        if type(r['value']) not in (int,float):raise ValueError('non-scalar graph output')
        vals[name]=Value(value=r['exact_fraction'] or str(r['value']),semantic=n.output_semantic,entity=n.entity)
        trace.append({'node':name,'formula_id':n.formula_id,'inputs':args,'source':r['evidence'],'exact':r['exact_fraction'] is not None})
    if time.monotonic()>end:raise TimeoutError('graph budget')
    return vals[target],trace
