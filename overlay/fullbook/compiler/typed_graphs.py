"""Two v3.1 evidence-only typed graph operations with mixed external port types.
Caller must supply independently verified conditions and scope. No raw routing here.
"""
from fractions import Fraction as F
import json,time,re
from .constraints import State
from .contract import P,records,BoundValue,evaluate,_numeric,_gate

def execute(plan_id,inputs,conditions,scope,budget_ms=100):
    start=time.monotonic();deadline=start+min(max(budget_ms,1),200)/1000
    p=records('graph_plans')[plan_id]
    if not scope or set(inputs)!=set(p['external_slots']) or _gate(p['conditions'],conditions)!=State.PASS:raise ValueError('graph scope, inputs or conditions')
    for k,v in inputs.items():
        spec=p['external_slots'][k]
        unit='s' if k in ('validated_worst_case_response','deadline') else 'mm²' if k=='cable_cross_section' else spec['unit']
        if not isinstance(v,BoundValue) or v.kind!=spec['quantity_kind'] or v.unit!=unit or v.scope!=scope or not v.exact:raise ValueError('graph typed input mismatch')
    def val(k):return _numeric(F(inputs[k].value))
    def integer(k):
        v=val(k)
        if v.denominator!=1 or v<0:raise ValueError('integer input')
        return int(v)
    def quantity(k,u):return [val(k),u]
    def checked(fid,args):
        if time.monotonic()>deadline:raise TimeoutError('graph budget')
        r=evaluate(fid,args,conditions,scope)
        if r['exact_fraction'] is None:raise ValueError('exact graph output required')
        return r,F(r['exact_fraction'])
    def require(*keys):
        if _gate(keys,conditions)!=State.PASS:raise ValueError('additional evidence conditions required')
    if plan_id=='bus_polling_deadline':
        require('worst_case_response_independently_validated','same_deadline_scope')
        r,cycle=checked('poll_cycle',{'stations':integer('stations'),**{k:quantity(k,'s') for k in ('request_time','response_time','other_per_station','fixed_time')}})
        w=val('validated_worst_case_response');d=val('deadline')
        if w<0 or d<0:raise ValueError('negative timing')
        result={'cycle_seconds':str(cycle),'worst_case_seconds':str(w),'deadline_seconds':str(d),'slack_seconds':str(d-w),'deadline_status':'PASS' if w<=d else 'FAIL','cycle_used_as_worst_case':False}
        source=[r['evidence']]
    elif plan_id=='mbp_power_and_length':
        require('mbp_safety_verified','mbp_power_verified','mbp_device_count_verified','mbp_reserve_verified')
        if inputs['table_id'].value!='table_b00640':raise ValueError('exact MBP table required')
        col=integer('current_limit_column');area=val('cable_cross_section')
        if not 1<=col<=6 or area not in (F(4,5),F(3,2)):raise ValueError('exact MBP coordinate required')
        if val('reserve')<F(9,1000):raise ValueError('FDE reserve below 9 mA')
        r,current=checked('mbp_current',{'stations':integer('stations'),'per_station':quantity('per_station','A'),'reserve':quantity('reserve','A')})
        flags=json.loads((P/'activation_policy.json').read_text())['table_review_flags']
        flagged={x if isinstance(x,str) else x.get('id',x.get('cell_id')) for x in flags}
        def cell(row,col):
            x=records('table_cells')[f'table_b00640:{row}:{col}']
            if x['id'] in flagged or x['review_status'] not in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed') or not x['value']:raise ValueError('table cell review gate')
            return x
        header=cell(0,col);limit=cell(2,col);length=cell(3 if area==F(4,5) else 4,col)
        if inputs['supply_type'].value!=header['value']:raise ValueError('supply type/column mismatch')
        if not re.fullmatch(r'\d+',limit['value']) or not re.fullmatch(r'\d+',length['value']):raise ValueError('nonexact table quantity')
        limit_a=F(limit['value'])/1000
        result={'current_A':str(current),'limit_A':str(limit_a),'current_status':'PASS' if current<=limit_a else 'FAIL','maximum_length_m':length['value'] if current<=limit_a else None,'table_cell_ids':[x['id'] for x in (header,limit,length)],'interpolation':False,'table_bound_not_system_guarantee':True}
        source=[r['evidence'],*[x['source'] for x in (header,limit,length)]]
    else:raise ValueError('unsupported typed graph')
    if time.monotonic()>deadline:raise TimeoutError('graph budget')
    return {'outputs':{'n2':result},'trace':[{'node':'n1','formula_id':p['nodes'][0]['formula_id'],'source':source[0]},{'node':'n2','operation_id':p['nodes'][1]['operation_id'],'source':source[1:]}],'automatic_answer_allowed':False,'caller_conditions_only':True}
