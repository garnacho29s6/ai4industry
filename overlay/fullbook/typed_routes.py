"""Explicitly scoped raw questions for advisory reference calculations.
No question IDs, option values, approximate interpretation or automatic answer selection.
Uses one shared typed assignment grammar, not one solver per question.
"""
import re
from fractions import Fraction as F
from .formula_engine import run, UNITS
from .bridge import norm
# scope -> (formula id, target aliases, explicit variable aliases)
# Scope names deliberately carry conditions where ambiguity matters.
SPECS={
 'tốc độ bit theo nhịp':('bit_rate',('tốc độ bit','v'),{'baud':('f','tần số nhịp','tốc độ nhịp'),'bits_per_symbol':('n','số bit mỗi nhịp')}),
 'chu kỳ bit':('bit_time',('chu kỳ bit','thời gian bit','t_b'),{'rate':('v','tốc độ bit')}),
 'thời gian phát khung':('frame_time',('thời gian phát khung','thời gian truyền khung'),{'payload':('dữ liệu','chiều dài dữ liệu'),'overhead':('phụ trợ','overhead'),'rate':('v','tốc độ bit')}),
 'lan truyền một chiều':('prop_delay',('thời gian lan truyền','t_s'),{'length':('l','chiều dài'),'speed':('u','vận tốc lan truyền')}),
 'lan truyền trong điện môi':('prop_dielectric',('thời gian lan truyền','t_s'),{'length':('l','chiều dài'),'epsilon':('ε','hằng số điện môi tương đối')}),
 'nyquist cho kênh không nhiễu':('nyquist',('tốc độ bit tối đa','dung lượng kênh'),{'bandwidth':('h','băng thông'),'levels':('x','số mức tín hiệu','số mức trạng thái')}),
 'shannon cho kênh có nhiễu':('shannon',('tốc độ bit tối đa','dung lượng kênh'),{'bandwidth':('h','băng thông'),'snr_linear':('s/n','tỉ lệ tín hiệu-nhiễu tuyến tính','tỷ lệ tín hiệu-nhiễu tuyến tính')}),
 'tỉ lệ bit lỗi':('ber',('ber','tỉ lệ bit lỗi'),{'errors':('số bit lỗi','số bit bị lỗi'),'total_bits':('tổng số bit','số bit truyền')}),
 'tỉ lệ lỗi còn lại':('residual_error',('r','tỉ lệ lỗi còn lại'),{'undetected_frames':('số khung lỗi không phát hiện'),'total_frames':('tổng số khung','số khung truyền')}),
 'mtbf khi truyền liên tục':('mtbf',('mtbf','t_mtbf','thời gian trung bình giữa hai lần lỗi'),{'frame':('n','chiều dài khung'),'rate':('v','tốc độ bit'),'residual':('r','tỉ lệ lỗi còn lại')}),
 'khoảng cách hamming':('hamming_distance',('hd','khoảng cách hamming'),{'a':('a','dãy thứ nhất'),'b':('b','dãy thứ hai')}),
 'parity chẵn':('parity_even',('bit parity','bit chẵn lẻ'),{'data':('dữ liệu','dãy bit')}),
 'parity lẻ':('parity_odd',('bit parity','bit chẵn lẻ'),{'data':('dữ liệu','dãy bit')}),
 'crc chia đa thức gf(2)':('crc_gf2',('phần dư','crc'),{'data':('dữ liệu','dãy bit'),'generator':('g','đa thức sinh')}),
 'lrc modbus ascii':('lrc_modbus',('lrc','byte lrc'),{'data':('dữ liệu hex','các byte hex')}),
 'tải rs-485':('rs485_load',('tổng tải','tổng tải đơn vị'),{'devices':('số thiết bị','số trạm'),'per_device':('tải mỗi thiết bị','tải mỗi trạm')}),
 'điện trở song song giống nhau':('parallel_termination',('điện trở tương đương','trở tương đương'),{'resistance':('r','điện trở mỗi nhánh'),'count':('số nhánh','số điện trở')}),
 'ethernet mac không vlan':('ethernet_frame',('chiều dài khung mac','số byte khung mac'),{'payload_bytes':('số byte dữ liệu','payload')}),
 'điện áp chế độ chung':('common_mode',('v_cm','điện áp chế độ chung'),{'offset':('v_os','điện áp lệch'),'noise':('v_noise','điện áp nhiễu'),'ground_diff':('v_gpd','chênh lệch điện áp đất')}),
 'uart với định dạng ký tự tường minh':('uart_length',('số bit mỗi ký tự','chiều dài ký tự'),{'start':('bit đầu','số bit đầu'),'data':('bit dữ liệu','số bit dữ liệu'),'parity':('bit parity','số bit parity'),'stop':('bit cuối','số bit cuối')}),
 'can cổ điển không nhồi bit không ifs':('can_frame_unstuffed',('số bit khung','chiều dài khung'),{'payload_bytes':('số byte dữ liệu','payload'),'arbitration_bits':('số bit trường phân xử','trường phân xử')}),
 'modbus rtu không khoảng lặng':('modbus_rtu_bytes',('số byte khung','chiều dài khung'),{'data_bytes':('số byte dữ liệu','payload')}),
 'modbus ascii':('modbus_ascii_chars',('số ký tự khung','số ký tự ascii'),{'data_bytes':('số byte dữ liệu','payload')}),
 'interbus lớp 2':('interbus_l2_bytes',('số byte khung','chiều dài khung'),{'payload_bytes':('số byte dữ liệu','payload')}),
 'foundation fieldbus dll':('ff_dll_bytes',('số byte khung dll','chiều dài khung dll'),{'user_bytes':('số byte dữ liệu sử dụng','payload')}),
 'as-i một lượt trao đổi':('asi_exchange',('thời gian trao đổi','thời gian một lượt'),{'gap_bits':('số bit khoảng nghỉ','khoảng nghỉ'),'bit_time':('t_b','chu kỳ bit')}),
 'hệ số vận tốc trong điện môi':('velocity_factor',('hệ số giảm tốc độ','hệ số vận tốc','k'),{'epsilon':('ε','hằng số điện môi tương đối')}),
 'lan truyền xấp xỉ 2e8 m/s':('prop_approx',('thời gian lan truyền','t_s'),{'length':('l','chiều dài')}),
 'tổng trễ tuần tự cùng tuyến':('total_delay',('tổng thời gian','tổng trễ'),{'frame_time':('thời gian phát khung','thời gian truyền khung'),'propagation':('thời gian lan truyền','t_s'),'other_delay':('trễ khác','thời gian khác')}),
 'snr db theo tỉ số công suất':('snr_db_to_linear',('tỉ số tuyến tính','s/n'),{'snr_db':('snr','s/n')}),
 'csma/cd bus dùng chung không trễ lặp':('csma_cd',('thỏa điều kiện csma/cd','đủ điều kiện'),{'frame':('n','chiều dài khung'),'rate':('v','tốc độ bit'),'length':('l','chiều dài cáp'),'speed':('u','vận tốc lan truyền')}),
 'csma/ca theo giáo trình không trễ lặp':('csma_ca',('thỏa điều kiện csma/ca','đủ điều kiện'),{'rate':('v','tốc độ bit'),'length':('l','chiều dài cáp'),'speed':('u','vận tốc lan truyền')}),
 'hiệu suất truyền dữ liệu với lỗi bit độc lập':('efficiency',('hiệu suất truyền dữ liệu','e'),{'payload_bits':('m','số bit dữ liệu'),'frame_bits':('n','số bit khung'),'ber':('p','tỉ lệ bit lỗi')}),
 'khả năng phát hiện lỗi hamming':('detectable_errors',('số bit lỗi chắc chắn phát hiện được','số bit lỗi tối đa'),{'distance':('hd','khoảng cách hamming')}),
 'parity hai chiều chẵn':('parity_2d',('ma trận sau thêm parity','ma trận kết quả'),{'rows':('ma trận','các hàng')}),
 'kích thước parity hai chiều':('parity_2d_size',('tổng số bit','số bit sau thêm parity'),{'rows':('số hàng','hàng'),'cols':('số cột','cột')}),
 'kiểm tra crc chia đa thức gf(2)':('crc_check',('phần dư bằng 0','chia hết đa thức sinh'),{'data':('bức điện nhận','dãy bit nhận'),'generator':('g','đa thức sinh')}),
 'nhồi bit 0 sau chuỗi bit 1':('stuff_ones',('dãy bit sau nhồi','dãy bit gửi'),{'data':('dữ liệu','dãy bit'),'threshold':('n','số bit 1 liên tiếp')}),
 'nhồi bit can trong đoạn được nhồi':('stuff_can',('dãy bit sau nhồi','dãy bit gửi'),{'data':('dữ liệu','dãy bit')}),
 'tổng dòng mbp có dự trữ tường minh':('mbp_current',('tổng dòng','tổng dòng tiêu thụ'),{'stations':('số trạm','n'),'per_station':('dòng mỗi trạm','dòng tiêu thụ mỗi trạm'),'reserve':('dự trữ','dự trữ fde')}),
 'modbus rtu khoảng lặng ba phẩy năm ký tự':('modbus_silence',('khoảng lặng','thời gian nghỉ'),{'bits_per_char':('số bit mỗi ký tự','bit mỗi ký tự'),'rate':('v','tốc độ bit')}),
 'chu kỳ as-i với độ dài trao đổi tường minh':('asi_cycle_example',('chu kỳ trao đổi','tổng thời gian'),{'exchanges':('số lượt trao đổi','số lượt'),'bits_per_exchange':('số bit mỗi lượt','bit mỗi lượt'),'bit_time':('t_b','chu kỳ bit')}),
 'chu kỳ polling tuần tự':('poll_cycle',('chu kỳ polling','chu kỳ bus'),{'stations':('số trạm','n'),'request_time':('thời gian yêu cầu',),'response_time':('thời gian trả lời',),'other_per_station':('trễ khác mỗi trạm',),'fixed_time':('trễ cố định',)}),
 'hiệu suất ethernet csma/cd lý tưởng':('ethernet_efficiency',('hiệu suất','e'),{'contention':('số khe tranh chấp','hệ số tranh chấp'),'rate':('v','tốc độ bit'),'length':('l','chiều dài cáp'),'speed':('u','vận tốc lan truyền'),'frame':('n','chiều dài khung')}),
 'beb ethernet sau xung đột':('ethernet_backoff_max',('số khe chờ tối đa','số khe tối đa'),{'collisions':('số lần xung đột','i')}),
 'padding ethernet mac không vlan':('ethernet_padding',('số byte đệm','padding'),{'payload_bytes':('số byte dữ liệu','payload')}),
 'không gian địa chỉ với toàn bộ mã được dùng':('address_space',('số địa chỉ','số mã địa chỉ'),{'bits':('số bit địa chỉ','n')}),
 'mã hóa 4b5b đủ nhóm':('encoding_4b5b',('số bit sau mã hóa','số bit mã'),{'data_bits':('số bit dữ liệu','n')}),
 'interbus lớp 1 theo giáo trình':('interbus_l1_bits',('số bit truyền','số bit lớp 1'),{'l2_bytes':('số byte lớp 2','byte lớp 2')}),
 'hiệu suất sử dụng bus':('bus_utilization',('hiệu suất sử dụng bus','hiệu suất'),{'useful_time':('thời gian hữu ích',),'total_time':('tổng thời gian',)}),
}
# Fix singleton alias string below by treating all strings as one alias.
PAT=re.compile(r'(?:Theo|Áp dụng(?: công thức)?)\s+([^,;]+),\s*(.+?)[.;]\s*(?:Hãy tính|Tính|Xác định)\s+(.+?)\s*\?',re.I)
NUM=r'[+-]?\d{1,10}(?:[.,]\d{1,8})?(?:(?:\s*[×x*]\s*10\s*\^\s*|[eE])[+-]?\d{1,2})?'

def number(s):
    if re.fullmatch(r'[+-]?\d{1,3}[.,]\d{3}',s):raise ValueError('ambiguous decimal')
    m=re.fullmatch(r'([+-]?\d{1,10}(?:[.,]\d{1,8})?)(?:(?:\s*[×x*]\s*10\s*\^\s*|[eE])([+-]?\d{1,2}))?',s)
    if not m:raise ValueError('number')
    exp=int(m[2] or 0)
    if abs(exp)>20:raise ValueError('exponent budget')
    return F(m[1].replace(',','.'))*F(10)**exp

def typed(text,dim,wide=False):
    if dim=='bool':
        if text.casefold() not in ('true','false'):raise ValueError('explicit boolean required')
        return text.casefold()=='true'
    if dim=='int':
        if not re.fullmatch(r'\d{1,20}' if wide else r'\d{1,8}',text):raise ValueError('integer count required')
        return int(text)
    if dim=='bit_string':
        if not re.fullmatch(r'[01]{1,256}',text):raise ValueError('binary string required')
        return text
    if dim=='rows':
        if not re.fullmatch(r'[01]{1,64}(?:\s*/\s*[01]{1,64}){0,63}',text):raise ValueError('explicit binary rows')
        return re.split(r'\s*/\s*',text)
    if dim=='bytes':
        if not re.fullmatch(r'[0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2}){0,127}',text):raise ValueError('explicit hex bytes')
        return [int(v,16) for v in text.split()]
    m=re.fullmatch('('+NUM+r')\s*(\S+)?',text)
    if not m:raise ValueError('typed quantity')
    u=m[2] or ('1' if dim=='scalar' else None)
    if u not in UNITS or UNITS[u][0]!=dim:raise ValueError('unit')
    return [number(m[1]),u]

def probe(q):
    from .bridge import load
    if q.get('description') or q.get('question_type')!='single_choice':return None
    stem=re.sub(r'\s+',' ',q['question']).strip()
    if len(stem)>1500:return None
    explicit=re.fullmatch(r'Theo mã công thức ([a-z0-9_]+),\s*(?:(.+?)[.;]\s*)?(?:Tính|Tra cứu)\s+([a-z0-9_]+)\s*\?',stem,re.I)
    if explicit:
        fid=explicit[1].lower()
        if explicit[3].lower()!=fid:return None
        rec=next((r for r in load('formula_registry.json') if r['id']==fid),None)
        if not rec or rec['status']!='reference_tested':return None
        aliases={k:(k,) for k in rec['inputs']}
        clauses=explicit[2] or ''
        pos=explicit.start(2) if explicit[2] else 0
    else:
        m=PAT.fullmatch(stem)
        if not m:return None
        spec=SPECS.get(norm(m[1]))
        if not spec:return None
        fid,targets,aliases=spec
        target=re.sub(r'\s+(?:là|bằng) bao nhiêu$','',norm(m[3]))
        if target not in targets:return None
        rec=next(r for r in load('formula_registry.json') if r['id']==fid)
        clauses=m[2];pos=m.start(2)
    alias={norm(a):k for k,vals in aliases.items() for a in ((vals,) if isinstance(vals,str) else vals)}
    # Semicolon-separated named assignments, no reading option values or skipping distractors.
    args={};spans={}
    for clause in clauses.split(';') if clauses else []:
        c=re.fullmatch(r'\s*(.+?)\s*=\s*(.*?)\s*',clause)
        if not c or norm(c[1]) not in alias:raise ValueError('unknown assignment')
        key=alias[norm(c[1])]
        if key in args:raise ValueError('duplicate assignment')
        args[key]=typed(c[2],rec['inputs'][key],wide=(fid=='crc_reflected_bytes' and key in ('mask','initial','xorout')));spans[key]=[pos+c.start(2),pos+c.end(2)];pos+=len(clause)+1
    # Protocol limits not established by reference engine alone.
    if fid in ('modbus_ascii_chars','modbus_rtu_bytes') and args.get('data_bytes',253)>252:raise ValueError('classic Modbus length')
    if fid=='ethernet_padding' and args.get('payload_bytes',1501)>1500:raise ValueError('classic MAC scope')
    if fid=='uart_length' and (args.get('start')!=1 or args.get('data') not in (7,8) or args.get('parity') not in (0,1) or args.get('stop') not in (1,2)):raise ValueError('UART scope')
    if fid=='frame_time' and sum(UNITS[v[1]][1]*v[0] for k,v in args.items() if k in ('payload','overhead'))<=0:raise ValueError('empty frame')
    if set(args)!=set(rec['inputs']):raise ValueError('missing/extra inputs')
    if fid in ('modbus_ascii_wire_bits','modbus_rtu_wire_bits') and args['data_bytes']>252:raise ValueError('classic Modbus length')
    result=run(fid,args)
    return {'candidate_id':fid,'required_slots':list(rec['inputs']),'slot_spans':spans,'span_view':'layout_normalized_stem','typed_inputs':args,'source':result['evidence'],'conditions':result['conditions'],'result':result['value'],'exact_fraction':result['exact_fraction'],'automatic_answer_allowed':False,'conditions_independently_verified':False,'route_kind':'explicit_registry_id' if explicit else 'scoped_assignment'}
