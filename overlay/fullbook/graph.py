"""Explicit typed graph compositions. Never routes a question or chooses an option.
All conditions must be asserted by the caller; an assertion is not source verification.
"""
from fractions import Fraction as F
from .formula_engine import run, qty, integer

# Fixed, reviewed compositions; no execution of arbitrary JSON operations.
REQUIRED = {
 'frame_plus_propagation': ('same_path','sequential_delays','other_delay_explicit'),
 'dielectric_propagation': ('relative_permittivity_model','no_double_factor'),
 'snr_db_capacity': ('noisy_channel','power_ratio_db'),
 'modbus_rtu_wire_time': ('classic_rtu','uart_explicit','gap_separate'),
 'interbus_wire_time': ('textbook_frame','no_extra_idle'),
 'ethernet_wire_time': ('classic_untagged','preamble_explicit','ifg_separate'),
 'bus_polling_deadline': ('same_cycle','all_cycle_delays_explicit'),
}
KEYS={
 'frame_plus_propagation': 'payload overhead rate length speed other_delay',
 'dielectric_propagation': 'length epsilon',
 'snr_db_capacity': 'bandwidth snr_db',
 'modbus_rtu_wire_time': 'data_bytes start data parity stop rate',
 'interbus_wire_time': 'payload_bytes rate',
 'ethernet_wire_time': 'payload_bytes preamble_overhead rate',
 'bus_polling_deadline': 'stations request_time response_time other_per_station fixed_time',
}

def execute(plan, inputs, confirmed_conditions):
    if plan not in REQUIRED:
        raise ValueError('unavailable graph; MBP table/conditions require review')
    if not isinstance(confirmed_conditions,(tuple,list,set,frozenset)) or set(confirmed_conditions)!=set(REQUIRED[plan]):
        raise ValueError('all applicability conditions must be explicit')
    if not isinstance(inputs,dict) or set(inputs)!=set(KEYS[plan].split()):
        raise ValueError('missing or extra graph slots')
    steps=[]; outputs={}; x=inputs
    def step(name,fid,args):
        r=run(fid,args); steps.append({'node':name,'inputs':args,**r});outputs[name]=r
        return F(r['exact_fraction']) if r['exact_fraction'] is not None else r['value']
    def pick(*keys):return {k:x[k] for k in keys}
    def wire(bits):return step('tx_seconds','frame_time',{'payload':[bits,'bit'],'overhead':[0,'bit'],'rate':x['rate']})
    if plan=='frame_plus_propagation':
        a=step('tx_seconds','frame_time',pick('payload','overhead','rate'))
        if a<=0:raise ValueError('empty frame')
        b=step('prop_seconds','prop_delay',pick('length','speed'))
        step('total_seconds','total_delay',{'frame_time':[a,'s'],'propagation':[b,'s'],'other_delay':x['other_delay']})
    elif plan=='dielectric_propagation':
        step('k','velocity_factor',pick('epsilon'));step('delay_seconds','prop_dielectric',pick('length','epsilon'))
    elif plan=='snr_db_capacity':
        ratio=step('linear_ratio','snr_db_to_linear',pick('snr_db'))
        step('capacity_bps','shannon',{'bandwidth':x['bandwidth'],'snr_linear':[ratio,'1']})
    elif plan=='modbus_rtu_wire_time':
        if not 0<=integer(x['data_bytes'])<=252 or x['start']!=1 or x['data']!=8 or x['parity'] not in (0,1) or x['stop'] not in (1,2):raise ValueError('classic RTU frame/UART scope')
        a=step('frame_bytes','modbus_rtu_bytes',pick('data_bytes'))
        b=step('bits_per_character','uart_length',pick('start','data','parity','stop'))
        wire(a*b);step('minimum_gap_seconds','modbus_silence',{'bits_per_char':b,'rate':x['rate']})
    elif plan=='interbus_wire_time':
        a=step('layer2_bytes','interbus_l2_bytes',pick('payload_bytes'))
        b=step('wire_bits','interbus_l1_bits',{'l2_bytes':a});wire(b)
    elif plan=='ethernet_wire_time':
        a=step('mac_bytes','ethernet_frame',pick('payload_bytes'))
        overhead=qty(x['preamble_overhead'],'bits')
        if overhead not in (0,64):raise ValueError('explicit MAC only or 8-byte preamble/SFD')
        wire(a*8+overhead)
    elif plan=='bus_polling_deadline':
        step('cycle_seconds','poll_cycle',x)
        # A bus cycle is not automatically worst-case response time. No deadline verdict.
    return {'plan_id':plan,'conditions':sorted(confirmed_conditions),'steps':steps,'outputs':outputs,'automatic_answer_allowed':False}
