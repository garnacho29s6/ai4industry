"""Explicit typed inputs only; never infer formula from raw question or emit an answer label.
Reference implementations, not a replacement for the production solver.
Each scalar input is (number, exact unit). No eval, locale parsing or implicit unit conversion.
"""
import math
from fractions import Fraction

# Exact, case-sensitive units. A byte is 8 bits; rates use decimal SI prefixes.
UNITS = {'bit':('bits',1),'byte':('bits',8),'bit/s':('rate',1),'kbit/s':('rate',1000),'Mbit/s':('rate',10**6),'Gbit/s':('rate',10**9),'kbps':('rate',1000),'Mbps':('rate',10**6),'MB/s':('rate',8*10**6),'Mb/s':('rate',10**6),'s':('time',1),'ms':('time',Fraction(1,1000)),'ns':('time',Fraction(1,10**9)),'us':('time',Fraction(1,10**6)),'µs':('time',Fraction(1,10**6)),'μs':('time',Fraction(1,10**6)),'Hz':('freq',1),'kHz':('freq',1000),'baud':('freq',1),'kbaud':('freq',1000),'Mbaud':('freq',10**6),'MHz':('freq',10**6),'m':('length',1),'km':('length',1000),'m/s':('speed',1),'1':('scalar',1),'dB':('db',1),'V':('voltage',1),'mV':('voltage',Fraction(1,1000)),'A':('current',1),'mA':('current',Fraction(1,1000)),'uA':('current',Fraction(1,10**6)),'Ω':('resistance',1),'ohm':('resistance',1),'kΩ':('resistance',1000),'UL':('load',1)}

def qty(pair,dim):
    if not isinstance(pair,(tuple,list)) or len(pair)!=2 or isinstance(pair[0],bool): raise ValueError('typed quantity required')
    n,u=pair
    if not isinstance(n,(int,float,Fraction)) or not math.isfinite(n): raise ValueError('finite numeric quantity required; resolve locale first')
    if u not in UNITS or UNITS[u][0]!=dim: raise ValueError('wrong or unknown unit: '+str(u))
    return Fraction(str(n))*UNITS[u][1]

def integer(x,minimum=0):
    if isinstance(x,bool) or not isinstance(x,int) or x<minimum: raise ValueError('invalid integer')
    return x

def positive(x):
    if x<=0: raise ValueError('expected positive')
    return x

def nonnegative(x):
    if x<0: raise ValueError('expected nonnegative')
    return x

def probability(x,zero=True):
    if not (0<=x<=1) or (not zero and x==0): raise ValueError('probability outside domain')
    return x

def bits(s):
    if not isinstance(s,str) or not s or set(s)-{'0','1'} or len(s)>100000: raise ValueError('binary string required')
    return s

def crc_remainder(data,g,append=True):
    data,g=bits(data),bits(g)
    if len(g)<2 or g[0]!='1' or g[-1]!='1': raise ValueError('invalid generator')
    k=len(g)-1; a=int(data,2) << (k if append else 0); v=int(g,2)
    while a.bit_length()>=len(g): a ^= v << (a.bit_length()-len(g))
    return format(a,f'0{k}b')

def parity_matrix(rows):
    if not isinstance(rows,list) or not rows or len(rows)>1000: raise ValueError('matrix')
    rows=[bits(r) for r in rows]; n=len(rows[0])
    if n>1000 or any(len(r)!=n for r in rows): raise ValueError('rectangular matrix required')
    augmented=[r+str(r.count('1')%2) for r in rows]
    return augmented+[''.join(str(sum(int(r[i]) for r in augmented)%2) for i in range(n+1))]

def run(formula_id, inputs):
    # No implicit data extraction. Exact keys required to avoid distractor values.
    import json
    from pathlib import Path
    registry={r['id']:r for r in json.loads((Path(__file__).parent/'formula_registry.json').read_text())}
    rec=registry.get(formula_id)
    if not rec or rec['status']!='reference_tested': raise ValueError('formula unavailable or review required')
    if not isinstance(inputs,dict) or set(inputs)!=set(rec['inputs']): raise ValueError('missing/extra inputs')
    x={k:(qty(inputs[k],dim) if dim not in ('int','bit_string','bytes','rows','bool') else inputs[k]) for k,dim in rec['inputs'].items()}
    q=lambda k:positive(x[k]); z=lambda k:nonnegative(x[k]); i=lambda k,m=0:integer(x[k],m)
    f=formula_id
    if f=='bit_rate': out=q('baud')*i('bits_per_symbol',1)
    elif f=='bit_time': out=1/q('rate')
    elif f=='frame_time': out=(z('payload')+z('overhead'))/q('rate')
    elif f=='prop_delay': out=z('length')/q('speed')
    elif f=='velocity_factor':
        if q('epsilon')<1: raise ValueError('epsilon < 1 outside model')
        out=1/math.sqrt(x['epsilon'])
    elif f=='prop_dielectric':
        if q('epsilon')<1: raise ValueError('epsilon < 1 outside model')
        out=z('length')*math.sqrt(x['epsilon'])/300000000
    elif f=='prop_approx': out=z('length')/200000000
    elif f=='total_delay': out=z('frame_time')+z('propagation')+z('other_delay')
    elif f=='nyquist': out=2*q('bandwidth')*math.log2(i('levels',2))
    elif f=='shannon': out=q('bandwidth')*math.log2(1+z('snr_linear'))
    elif f=='snr_db_to_linear': out=10**(float(x['snr_db'])/10)
    elif f=='csma_cd': out=q('frame')/q('rate')>2*z('length')/q('speed')
    elif f=='csma_ca': out=1/q('rate')>2*z('length')/q('speed')
    elif f=='ber':
        a,b=i('errors'),i('total_bits',1)
        if a>b: raise ValueError('errors > bits')
        out=Fraction(a,b)
    elif f=='residual_error':
        a,b=i('undetected_frames'),i('total_frames',1)
        if a>b: raise ValueError('errors > frames')
        out=Fraction(a,b)
    elif f=='mtbf': out=q('frame')/(q('rate')*probability(x['residual'],False))
    elif f=='efficiency':
        m,n=i('payload_bits'),i('frame_bits',1)
        if m>n: raise ValueError('payload > frame')
        out=m*float(1-probability(x['ber']))**n/n
    elif f=='hamming_distance':
        a,b=bits(x['a']),bits(x['b'])
        if len(a)!=len(b): raise ValueError('unequal lengths')
        out=sum(u!=v for u,v in zip(a,b))
    elif f=='detectable_errors': out=i('distance',1)-1
    elif f=='parity_even': out=bits(x['data']).count('1')%2
    elif f=='parity_odd': out=1-bits(x['data']).count('1')%2
    elif f=='parity_2d': out=parity_matrix(x['rows'])
    elif f=='parity_2d_size': out=(i('rows',1)+1)*(i('cols',1)+1)
    elif f=='crc_gf2': out=crc_remainder(x['data'],x['generator'])
    elif f=='crc_check': out=set(crc_remainder(x['data'],x['generator'],False))=={'0'}
    elif f in ('stuff_ones','stuff_can'):
        s=bits(x['data']); threshold=i('threshold',1) if f=='stuff_ones' else 5
        last=None;count=0;out=''
        for bit in s:
            count=count+1 if bit==last else 1;last=bit;out+=bit
            if count==threshold and (f=='stuff_can' or bit=='1'):
                last='1' if bit=='0' else '0';out+=last;count=1
    elif f=='lrc_modbus':
        a=x['data']
        if not isinstance(a,list) or not a or any(integer(v)>255 for v in a): raise ValueError('byte array')
        out=f'{(-sum(a))&255:02X}'
    elif f=='common_mode': out=x['offset']+x['noise']+x['ground_diff']
    elif f=='rs485_load': out=i('devices')*q('per_device')
    elif f=='parallel_termination': out=q('resistance')/i('count',1)
    elif f=='mbp_current': out=i('stations')*z('per_station')+z('reserve')
    elif f=='uart_length': out=i('start',1)+i('data',1)+i('parity')+i('stop',1)
    elif f=='modbus_ascii_chars': out=2*(i('data_bytes')+3)+3
    elif f=='modbus_rtu_bytes': out=i('data_bytes')+4
    elif f=='modbus_silence': out=Fraction(7,2)*i('bits_per_char',1)/q('rate')
    elif f=='asi_cycle_example': out=i('exchanges',1)*i('bits_per_exchange',1)*q('bit_time')
    elif f=='poll_cycle': out=i('stations',1)*(z('request_time')+z('response_time')+z('other_per_station'))+z('fixed_time')
    elif f=='ethernet_efficiency': out=1/(1+2*z('contention')*q('rate')*z('length')/(q('speed')*q('frame')))
    elif f=='ethernet_backoff_max':
        n=i('collisions',1)
        if n>=16: raise ValueError('abort after 16 collisions')
        out=2**min(n,10)-1
    elif f=='ethernet_padding': out=max(0,46-i('payload_bytes'))
    elif f=='ethernet_frame':
        n=i('payload_bytes')
        if n>1500: raise ValueError('outside untagged classic Ethernet')
        out=18+max(n,46)
    elif f=='can_frame_unstuffed':
        n=i('payload_bytes'); a=i('arbitration_bits')
        if n>8 or a not in (12,32): raise ValueError('classical CAN frame only')
        out=1+a+6+8*n+16+2+7
    elif f=='interbus_l2_bytes':
        n=i('payload_bytes')
        if n>512: raise ValueError('payload above textbook limit')
        out=n+6
    elif f=='interbus_l1_bits': out=i('l2_bytes')*13
    elif f=='ff_dll_bytes':
        n=i('user_bytes')
        if n>251: raise ValueError('outside textbook payload')
        out=n+12
    elif f=='asi_exchange':
        gap=i('gap_bits',3)
        if gap>8: raise ValueError('gap outside book range')
        out=(14+7+gap)*q('bit_time')
    elif f=='bus_utilization':
        a,b=z('useful_time'),q('total_time')
        if a>b: raise ValueError('useful time > total time')
        out=a/b
    elif f=='address_space':
        n=i('bits');
        if n>64: raise ValueError('unsupported width')
        out=2**n
    elif f=='encoding_4b5b':
        n=i('data_bits')
        if n%4: raise ValueError('not complete 4-bit groups')
        out=n//4*5
    elif f in ('optical_critical_printed','optical_critical_snell','optical_acceptance_printed','optical_acceptance_general'):
        n1,n2=q('n1'),q('n2')
        if n1<=n2: raise ValueError('core index must exceed cladding index')
        if f=='optical_critical_printed':
            if x['acknowledge_printed_conflict'] is not True: raise ValueError('explicit printed-conflict acknowledgement required')
            out=math.atan(n1/n2)
        elif f=='optical_critical_snell': out=math.asin(n2/n1)
        else:
            n0=q('external_index')
            if f=='optical_acceptance_printed' and n0!=1: raise ValueError('printed formula assumes external index=1')
            a=(n1*n1-n2*n2)/(n0*n0)
            if a>1: raise ValueError('no real angle for stated equality')
            out=math.asin(math.sqrt(a))
    elif f in ('can_crc_polynomial','ethernet_crc_polynomial','modbus_crc_polynomial','can_crc15_remainder'):
        can=format(sum(1<<j for j in (15,14,10,8,7,4,3,0)),'016b')
        eth=format(sum(1<<j for j in (32,26,23,22,16,12,11,10,8,7,5,4,2,1,0)),'033b')
        if f=='can_crc_polynomial':out=can
        elif f=='ethernet_crc_polynomial':out=eth
        elif f=='modbus_crc_polynomial':out='1010000000000001'
        else:out=crc_remainder(x['data'],can)
    elif f=='crc_code_8i':
        n=i('data_bytes',1)
        if n>15:raise ValueError('outside DIN example')
        out=[8*n+8,8*n]
    elif f=='crc_ft2_check_byte':
        data=bits(x['data']);last=x['parity_last']
        if type(last) is not bool or len(data)%8 or not 8<=len(data)<=120:raise ValueError('whole 1..15 bytes, explicit parity position')
        r=crc_remainder(data,'11100101');p=str(r.count('1')%2)
        out=''.join('1' if c=='0' else '0' for c in (r+p if last else p+r))
    elif f=='crc_reflected_bytes':
        data=x['data']; w=i('width',8); mask=i('mask',1); initial=i('initial'); xorout=i('xorout')
        if w>64 or any(k>=1<<w for k in (mask,initial,xorout)) or not mask&(1<<(w-1)):raise ValueError('invalid CRC register parameters')
        if not isinstance(data,list) or not data or len(data)>100000 or any(integer(v)>255 for v in data):raise ValueError('byte array required')
        reg=initial
        for b in data:
            reg^=b
            for _ in range(8):reg=(reg>>1)^mask if reg&1 else reg>>1
        out=format(reg^xorout,f'0{(w+3)//4}X')
    elif f in ('ethernet_collision_probability','ethernet_collision_beb_capped'):
        n=i('collision_number',2)
        if n>(11 if f=='ethernet_collision_probability' else 16):raise ValueError('outside stated recurrence domain')
        out=Fraction(1,2**sum(min(j,10) for j in range(1,n)))
    elif f=='profibus_fdl_bytes':
        sd=i('sd',1);n=i('payload_bytes')
        if sd==1 and n==0:out=6
        elif sd==2 and 1<=n<=246:out=9+n
        elif sd==3 and n==8:out=14
        elif sd==4 and n==0:out=3
        else:raise ValueError('SD type/payload mismatch')
    elif f=='ff_physical_bytes':out=i('dll_bytes',1)+i('preamble_bytes',1)+2
    elif f=='csma_cd_min_bits':out=math.floor(2*z('length')*q('rate')/q('speed'))+1
    elif f=='csma_cd_max_length_bound':out=q('frame')*q('speed')/(2*q('rate'))
    elif f=='csma_ca_max_length_bound':out=q('speed')/(2*q('rate'))
    elif f=='modbus_ascii_wire_bits':out=(2*(i('data_bytes')+3)+3)*10
    elif f=='modbus_rtu_wire_bits':out=(i('data_bytes')+4)*11
    elif f=='parity_2d_syndrome':
        rows=x['rows']
        if not isinstance(rows,list) or not 2<=len(rows)<=1000:raise ValueError('matrix with parity row required')
        rows=[bits(r) for r in rows]; n=len(rows[0])
        if not 2<=n<=1000 or any(len(r)!=n for r in rows):raise ValueError('rectangular matrix required')
        out={'odd_rows':[i for i,r in enumerate(rows) if r.count('1')%2], 'odd_columns':[j for j in range(n) if sum(int(r[j]) for r in rows)%2]}
    elif f=='rs485_max_devices':out=math.floor(z('limit')/q('per_device'))
    elif f=='mbp_station_current_bound':
        limit,reserve=z('limit'),z('reserve')
        if reserve>limit:raise ValueError('reserve exceeds current limit')
        out=math.floor((limit-reserve)/q('per_station'))
    elif f=='common_mode_average':out=(x['va']+x['vb'])/2
    elif f=='differential_voltage':out=x['va']-x['vb']
    elif f=='termination_current':out=x['voltage']/q('resistance')
    elif f=='router_addresses':out=i('networks',1)
    elif f=='hdlc_frame_unstuffed':
        a=i('address_bits'); c=i('fcs_bits');n=i('data_bits')
        if a not in (8,16) or c not in (16,32):raise ValueError('invalid address/FCS width')
        out=16+a+8+n+c
    elif f in ('destuff_ones','destuff_can'):
        data=bits(x['data']); threshold=i('threshold',1) if f=='destuff_ones' else 5
        last=None;count=0;pos=0;decoded=[]
        while pos<len(data):
            b=data[pos];pos+=1;decoded.append(b)
            count=count+1 if b==last else 1;last=b
            if count==threshold and (f=='destuff_can' or b=='1'):
                expected='1' if b=='0' else '0'
                if pos>=len(data) or data[pos]!=expected:raise ValueError('missing/invalid stuffed bit')
                pos+=1;last=expected;count=1
        out=''.join(decoded)
    elif f=='minimum_bits_for_symbols':out=(i('symbols',2)-1).bit_length()
    elif f=='book_information_bits':
        k=i('power')
        if k>3:raise ValueError('book convention only bit through Gbit')
        out=z('quantity')*1024**k
        if out.denominator!=1:raise ValueError('fractional bits')
    else: raise ValueError('no implementation')
    if isinstance(out,float) and not math.isfinite(out):raise ValueError('nonfinite result')
    return {'formula_id':f,'value':float(out) if isinstance(out,Fraction) else out,'unit':rec['output_unit'],'exact_fraction':str(out) if isinstance(out,Fraction) else None,'evidence':rec['source'],'conditions':rec['conditions'],'automatic_answer_allowed':False}
