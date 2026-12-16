import json,hashlib
from pathlib import Path
P=Path(__file__).parent
sha=hashlib.sha256(Path('/mnt/data/Data-AI4I-Hackathon.pdf').read_bytes()).hexdigest()
Q={}
def q(id,dim,symbol,*aliases,domain='positive'):
 Q[id]={'dimension':dim,'symbol':symbol,'aliases':list(aliases),'domain':domain};return id
q('rate','rate','v','tốc độ bit','tốc độ truyền','tốc độ truyền bit')
q('clock','frequency','f','tần số nhịp','tần số nhịp bus')
q('per_tick','count','n','số bit mỗi nhịp','số bit trong một nhịp',domain='positive_integer')
q('period','time','T_B','chu kỳ bit','thời gian bit')
q('bits','bits','N','số bit','số bit dữ liệu','chiều dài bức điện',domain='positive_integer')
q('serialization','time','T','thời gian truyền bức điện','thời gian truyền toàn bộ số bit','thời gian phát bức điện')
q('distance','length','l','chiều dài dây dẫn','chiều dài cáp','chiều dài đường truyền','khoảng cách truyền')
q('speed','speed','u','vận tốc lan truyền tín hiệu','tốc độ lan truyền tín hiệu','vận tốc lan truyền')
q('vacuum','speed','c','tốc độ ánh sáng trong chân không')
q('factor','ratio','k','hệ số giảm tốc độ','hệ số giảm tốc độ truyền','hệ số vận tốc',domain='unit_positive')
q('epsilon','ratio','ε','hằng số điện môi',domain='at_least_one')
q('propagation','time','T_S','thời gian lan truyền','thời gian lan truyền tín hiệu')
q('roundtrip','time','T_RT','thời gian lan truyền khứ hồi','thời gian lan truyền hai chiều')
q('prop_ratio','ratio','a','tỷ số thời gian lan truyền trên chu kỳ bit','tỉ số thời gian lan truyền trên chu kỳ bit','tỷ số thời gian lan truyền và chu kỳ bit')
q('ber','ratio','p','tỉ lệ bit lỗi','tỷ lệ bit lỗi','xác suất bit lỗi',domain='unit')
q('total_bits','bits','N','tổng số bit','tổng số bit truyền','tổng số bit được truyền đi',domain='positive_integer')
q('error_bits','bits','m','số bit lỗi','số bit bị lỗi',domain='nonnegative_integer')
q('residual','ratio','R','tỉ lệ lỗi còn lại','tỷ lệ lỗi còn lại',domain='unit')
q('total_frames','count','N','tổng số bức điện','tổng số bức điện được truyền','tổng số khung',domain='positive_integer')
q('error_frames','count','m','số bức điện lỗi không phát hiện được','số bức điện bị lỗi không phát hiện được','số khung lỗi không phát hiện được',domain='nonnegative_integer')
q('mtbf','time','T_MTBF','thời gian trung bình giữa hai lần lỗi','thời gian trung bình giữa hai lỗi','mtbf')
q('frame_bits','bits','n','chiều dài bức điện','số bit bức điện','chiều dài khung','số bit khung',domain='positive_integer')
q('min_frame','bits','n_min','số bit tối thiểu','chiều dài bức điện tối thiểu','số bit bức điện tối thiểu','chiều dài khung tối thiểu',domain='positive_integer')
q('length_bound','length','l_lim','cận trên chiều dài dây dẫn','cận trên chiều dài đường truyền')
q('rate_bound','rate','v_lim','cận trên tốc độ bit','cận trên tốc độ truyền')
q('base_frames','count','N','số bức điện ban đầu','số bức điện không lỗi','số bức điện khi không có lỗi',domain='positive_integer')
q('retries','count','r','số bức điện gửi lại','số lần gửi lại','số bức điện phải gửi lại',domain='nonnegative_integer')
q('frames','count','M','tổng số bức điện','số bức điện trong chu kỳ',domain='positive_integer')
q('cycle','time','T','thời gian chu kỳ bus','chu kỳ bus','thời gian một chu kỳ bus')
q('hd','count','HD','khoảng cách hamming',domain='positive_integer')
q('detect','count','d','số bit lỗi chắc chắn phát hiện được','số bit lỗi tối đa chắc chắn phát hiện được',domain='nonnegative_integer')
q('payload','bytes','m','số byte dữ liệu','chiều dài dữ liệu','độ dài dữ liệu',domain='nonnegative_integer')
q('padding','bytes','P','số byte pad','số byte đệm','số byte padding',domain='nonnegative_integer')
q('mac_data','bytes','D','chiều dài ô dữ liệu sau khi đệm','số byte dữ liệu và pad',domain='positive_integer')
R=[]
def rel(id,scope,out,expr,pages,blocks,condition,inv=True):
 R.append(dict(id=id,scope=scope,target=out,expression=expr,source=dict(document='Data-AI4I-Hackathon.pdf',document_sha256=sha,pdf_pages=pages,block_ids=blocks,verification='visual PDF check'),condition=condition,invertible=inv,status='verified'))
def mul(a,b):return ['mul',a,b]
def div(a,b):return ['div',a,b]
def add(a,b):return ['add',a,b]
def sub(a,b):return ['sub',a,b]
def const(x):return ['const',str(x)]
rel('clock_rate','bit','rate',mul('clock','per_tick'),[33],['b00105'],'n bits per clock tick')
rel('bit_period','bit','period',div(const(1),'rate'),[33],['b00109'],'bit period is reciprocal of bit rate')
rel('serialization','bit','serialization',div('bits','rate'),[33,79],['b00105','b00388'],'serialization only; no propagation/processing')
rel('propagation','prop','propagation',div('distance','speed'),[34],['b00113','b00114'],'one-way, uniform signal speed')
rel('roundtrip','prop','roundtrip',mul(const(2),'propagation'),[79,81],['b00388','b00400'],'same path in both directions; no repeater delay')
rel('speed_factor','dielectric','speed',mul('factor','vacuum'),[34],['b00113','b00114'],'uniform dielectric')
rel('dielectric_factor','dielectric','factor',div(const(1),['sqrt','epsilon']),[34],['b00115'],'textbook dielectric relation; exact rational roots only')
rel('prop_ratio','prop','prop_ratio',div('propagation','period'),[33,34],['b00109','b00113'],'derived ratio of one-way propagation and bit period')
rel('ber','ber','ber',div('error_bits','total_bits'),[82,83],['b00418'],'observed bit error fraction')
rel('residual','residual','residual',div('error_frames','total_frames'),[83],['b00420'],'undetected erroneous telegram fraction')
rel('mtbf','mtbf','mtbf',div('frame_bits',mul('rate','residual')),[83],['b00423','b00424'],'continuous frames of same length')
rel('csma_cd_min_frame','cd','min_frame',['floor_plus_one',mul('rate','roundtrip')],[79],['b00388'],'strict n/v > 2Ts; minimum integer bit count; ignores additional protocol minima',False)
rel('csma_cd_length_bound','cd','length_bound',div(mul('frame_bits','speed'),mul(const(2),'rate')),[79],['b00388'],'strict upper boundary, NOT inclusive maximum',False)
rel('csma_cd_rate_bound','cd','rate_bound',div(mul('frame_bits','speed'),mul(const(2),'distance')),[79],['b00388'],'strict upper boundary, NOT inclusive maximum',False)
rel('csma_ca_length_bound','ca','length_bound',div('speed',mul(const(2),'rate')),[81],['b00400','b00401'],'textbook CSMA/CA strict upper boundary, NOT inclusive maximum',False)
rel('csma_ca_rate_bound','ca','rate_bound',div('speed',mul(const(2),'distance')),[81],['b00400','b00401'],'textbook CSMA/CA strict upper boundary, NOT inclusive maximum',False)
rel('asi_frames','asi','frames',add('base_frames','retries'),[225,226],['b01347','b01348','b01350','b01352'],'each retry adds one telegram')
rel('asi_cycle','asi','cycle',mul(mul('frames','frame_bits'),'period'),[226],['b01348','b01350','b01352'],'same bit count and bit time for each telegram')
rel('hamming_detect','hd','detect',sub('hd',const(1)),[83,84,85,87],['b00427','b00441','b00452'],'minimum Hamming distance; detection guarantee, not correction')
rel('eth_padding','pad','padding',['max0',sub(const(46),'payload')],[244],['b01465'],'Ethernet/802.3 minimum payload incl. pad 46 bytes, untagged; payload <=1500',False)
rel('eth_mac_data','pad','mac_data',add('payload','padding'),[244],['b01465'],'untagged Ethernet data and pad',False)
S={
'bit':{'aliases':['truyền bit','tốc độ bit','chu kỳ bit','thời gian phát bức điện'],'scopes':['bit']},
'prop':{'aliases':['lan truyền một chiều','thời gian lan truyền','tỷ số lan truyền','tỉ số lan truyền'],'scopes':['prop','bit']},
'dielectric':{'aliases':['lan truyền trong điện môi','điện môi không từ tính'],'scopes':['prop','bit','dielectric'],'constants':{'vacuum':'300000000'}},
'ber':{'aliases':['tỉ lệ bit lỗi','tỷ lệ bit lỗi','ber'],'scopes':['ber']},
'residual':{'aliases':['tỉ lệ lỗi còn lại','tỷ lệ lỗi còn lại'],'scopes':['residual']},
'mtbf':{'aliases':['mtbf','thời gian trung bình giữa hai lần lỗi','mtbf truyền liên tục'],'scopes':['mtbf']},
'cd':{'aliases':['điều kiện csma/cd','ràng buộc csma/cd'],'scopes':['cd','prop']},
'ca':{'aliases':['điều kiện csma/ca trong giáo trình','ràng buộc csma/ca trong giáo trình'],'scopes':['ca','prop']},
'asi':{'aliases':['chu kỳ bus as-i','chu kỳ as-i'],'scopes':['asi']},
'hd':{'aliases':['khoảng cách hamming','hamming'],'scopes':['hd']},
'pad':{'aliases':['padding ethernet không vlan','pad ethernet không vlan','đệm ethernet không vlan'],'scopes':['pad']}}
# Scope-specific symbols: don't confuse n per clock with n frame length, T time with another scope.
# Propagation uses bit period/rate only (not per_tick and serialization) to avoid n/N collisions.
S['prop']['exclude']=['clock_rate','serialization'];S['dielectric']['exclude']=['clock_rate','serialization'];S['cd']['exclude']=['prop_ratio'];S['ca']['exclude']=['prop_ratio']
# explicit input aliases only. Keep the source's printed symbols where defined; derived labels marked above.
# p244 block b01464 anchors adjacent padding statement; add source block precise after locating.
json.dump({'quantities':Q,'relations':R,'scopes':S},open(P/'advanced_formula_kb.json','w'),ensure_ascii=False,indent=2)
