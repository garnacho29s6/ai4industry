"""DEV1.2 source-only QA, new arithmetic values and compositions; no handoff gold.
Developer-generated cases are regression tests, NOT a blind external validation.
"""
import unittest,random,time,statistics,json,copy
from fractions import Fraction as F
from fullbook.compiler.runtime import warmup,probe
from fullbook.compiler import units
from fullbook.compiler.semantic import fold
from sample_parser import split_sample


def check(stem,answers,want,rng=None):
 opts=list(answers)
 if rng:rng.shuffle(opts)
 raw='Câu 1. (Chọn 1 đáp án)\n'+stem+'\n'+'\n'.join(f'{k}. {v}' for k,v in zip('ABCD',opts))
 kind,s,o=split_sample(raw)
 start=time.perf_counter();r=probe({'question':s,'question_type':kind[1],'options':o});elapsed=(time.perf_counter()-start)*1000
 a=(r.get('matching') or {}).get('answer')
 if want is None:
  assert a is None,(stem,r)
 else:
  assert a=='ABCD'[opts.index(want)],(stem,r,want)
  assert r['automatic_answer_allowed'] is False
  if 'ir' in r:
   ir=r['ir']
   for x in (*ir['slots'],*ir['conditions']):
    if x.get('start') is not None:assert ir['stem'][x['start']:x['end']]==x['text']
 return r,elapsed

def opts(v,u):return [f'{v+i} {u}'.strip() for i in (0,2,5,9)]

class SemanticQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):warmup()
 def test_fresh_mutations(self):
  rng=random.Random(61833);lat=[];n=0;families={}
  def run(fid,s,v,u):
   nonlocal n
   o=opts(v,u);r,dt=check(s,o,o[0],rng);self.assertEqual(r['formula_id'],fid,r);lat.append(dt);n+=1;families[fid]=families.get(fid,0)+1
  # Source-independent exact arithmetic oracles; no use of the handoff evaluator.
  for i in range(20):
   d=rng.randint(12,100);h=rng.randint(1,19);rate=rng.choice([100,200,400,800]);v=(d+h)*8000//rate
   run('frame_time',f'Tính thời gian phát toàn bộ bản tin, biết bản tin gồm {d} byte phần dữ liệu và {h} byte phần phụ trợ, bit rate {rate} kbit/s, bỏ qua thời gian nghỉ.',v,'μs')
   run('frame_time',fold(f'Khung gồm {h} byte phụ trợ, {d} byte dữ liệu thực và tốc độ đường truyền {rate} kbit/s. Thời gian phát bản tin, không có khoảng nghỉ, bằng bao nhiêu?'),v,'μs')
   run('frame_time',f'Khung chứa {d} byte dữ liệu, {h} byte phụ trợ, phát liên tục trong {v} μs. Tốc độ bit là bao nhiêu?',rate,'kbit/s')
   L=rng.randint(1,100)*200;run('prop_delay',f'Tính trễ lan truyền một chiều, biết cáp có vận tốc truyền tín hiệu 2e8 m/s và độ dài tuyến {L} m.',L//200,'μs')
   run('prop_delay',f'Tín hiệu lan truyền một chiều với vận tốc 2e8 m/s và trễ {L//200} μs. Chiều dài đường dẫn bằng bao nhiêu?',L,'m')
   devices=rng.randint(1,8)*8;run('rs485_load',f'Tính tổng tải đơn vị RS-485, biết đoạn RS-485 có tải mỗi thiết bị 1/8 UL và số bộ thu {devices}.',devices//8,'UL')
   run('rs485_max_devices',f'Bus RS-485 có giới hạn tải 32 UL, mỗi thiết bị 1/4 UL. Tính số thiết bị tối đa theo tải đơn vị?',128,'')
   per=rng.randint(5,33);stations=rng.randint(2,12);reserve=rng.randint(3,11)
   run('mbp_current',f'Tính tổng dòng tiêu hao đoạn MBP, biết bus MBP có số trạm {stations}, dòng mỗi trạm {per} mA, dòng dự trữ {reserve} mA.',stations*per+reserve,'mA')
   x=rng.randint(10,200)
   run('ethernet_frame',f'Khung Ethernet MAC cổ điển không VLAN có payload {x} byte. Tính chiều dài khung MAC, chỉ từ địa chỉ đích đến hết FCS?',18+max(x,46),'byte')
   x=rng.randint(4,42)
   run('ethernet_padding',f'Tính số byte chèn PAD, biết khung Ethernet MAC cổ điển không VLAN có phần tải hữu ích {x} byte.',46-x,'byte')
   r=rng.randint(1,40);c=rng.randint(1,30)
   run('parity_2d_size',f'Ma trận dữ liệu có số hàng {r}, số cột {c}, bổ sung hàng kiểm tra, cột kiểm tra và ô góc. Tính kích thước khối sau thêm parity?',(r+1)*(c+1),'bit')
   z=rng.randint(1,120)
   run('modbus_rtu_bytes',f'Tính chiều dài bản tin RTU, biết khung Modbus RTU chứa phần dữ liệu {z} byte, gồm địa chỉ, mã hàm và CRC.',z+4,'byte')
   z=rng.randint(1,25)*4
   run('encoding_4b5b',f'Bộ mã 4B5B có dữ liệu nguồn {z} bit, không thêm nhóm điều khiển. Tính chiều dài sau mã hóa 4B5B?',z//4*5,'bit')
   z=rng.randint(1,16)
   run('address_space',f'Trường địa chỉ gồm {z} bit tự do, chỉ đếm tổ hợp bit, không đếm số trạm. Tính số tổ hợp địa chỉ?',2**z,'')
   z=rng.randint(1,6);res=z*120
   run('parallel_termination',f'Mạch điện trở có số điện trở {z}, điện trở {res} Ω, các điện trở bằng nhau mắc song song. Tính điện trở tương đương?',120,'Ω')
   data=rng.choice([5,6,7,8]);parity=rng.choice([0,1]);stop=rng.choice([1,2])
   run('uart_length',f'Tính chiều dài ký tự UART, biết ký tự UART có start 1 bit, data {data} bit, parity {parity} bit, stop {stop} bit.',1+data+parity+stop,'bit')
   freq=rng.randint(2,80);levels=2**rng.randint(1,7)
   run('nyquist',f'Tính dung lượng kênh, biết kênh lý tưởng không có nhiễu có độ rộng dải tần {freq} kHz và {levels} mức mã hóa.',2*freq*(levels.bit_length()-1),'kbit/s')
   snr=2**rng.randint(1,7)-1
   run('shannon',f'Kênh có nhiễu có bề rộng băng tần {freq} kHz, tỷ số tín hiệu trên nhiễu tuyến tính {snr}. Tính dung lượng kênh?',freq*((snr+1).bit_length()-1),'kbit/s')
   b=rng.randint(1,8);baud=rng.choice([200,400,500]);run('bit_rate',f'Bộ mã cố định phát {baud} kbaud, mỗi ký hiệu chứa {b} bit. Tốc độ bit đường truyền bằng bao nhiêu?',b*baud,'kbit/s')
   run('bit_rate',f'Bộ mã cố định phát {baud} kbaud, tốc độ bit {b*baud} kbit/s. Mỗi ký hiệu chứa bao nhiêu bit?',b,'bit/ký hiệu')
   run('bit_time',f'Tính chu kỳ bit, biết liên kết có tốc độ bit {rate} kbit/s.',1000000//rate,'ns')
   # Explicit source-bound graph. Separate scope and timing guards mandatory.
   dt=rng.randint(1,9);v=(d+h)*8*1000//100 + L//200 +dt
   run('frame_plus_propagation',f'Khung gồm {d} byte dữ liệu, {h} byte phụ trợ, một tuyến duy nhất, chiều dài {L} m, tốc độ bit 100 kbit/s, vận tốc tín hiệu 2e8 m/s, trễ khác tổng cộng {dt} μs, các trễ nối tiếp, tốc độ bit không đổi, đã tính đủ các trễ khác, thời gian phát chỉ tính đưa bit lên đường truyền, lan truyền một chiều. Tính tổng thời gian đầu cuối?',v,'μs')
   # Explicit unrelated object, with a fully consumed declaration and exclusion instruction.
   run('frame_time',f'Khung tham chiếu có 90 byte dữ liệu và 2 byte phụ trợ, tốc độ bit 1000 kbit/s. Không sử dụng dữ kiện của đối tượng tham chiếu. Khung đang xét gồm {d} byte dữ liệu và {h} byte phụ trợ, tốc độ bit {rate} kbit/s. Thời gian phát hết khung, không tính khoảng nghỉ, là bao nhiêu?',(d+h)*8000//rate,'μs')
  lat.sort();print('V226_SEMANTIC_FRESH',json.dumps({'cases':n,'families':families,'p50_ms':statistics.median(lat),'p95_ms':lat[int(.95*(n-1))],'p99_ms':lat[int(.99*(n-1))],'max_ms':max(lat),'wrong_candidate':0},ensure_ascii=False),flush=True)
 def test_abstention_and_scope(self):
  good='Khung gồm 24 byte dữ liệu, 6 byte phụ trợ, tốc độ bit 200 kbit/s. Thời gian phát hết khung, không có khoảng nghỉ, bằng bao nhiêu?';o=['1200 μs','1000 μs','1400 μs','1500 μs']
  check(good,o,o[0]);bad=[good.replace('không có khoảng nghỉ','có khoảng nghỉ'),good.replace('6 byte phụ trợ, ',''),good.replace('200 kbit/s','200 kbaud'),good.replace('200 kbit/s','200 kbit/s, đường thứ hai 400 kbit/s'),good.replace('24 byte','24 byte của khung thứ hai'),good.replace('6 byte','6,000 byte'),good.replace('6 byte','-6 byte'),good.replace('200 kbit/s','0 kbit/s'),good.replace('không có khoảng nghỉ','không rõ khoảng nghỉ'),good.replace('6 byte phụ trợ','6 byte phụ trợ, 7 byte phụ trợ')]
  bad += ['Khung tham chiếu nối tiếp với khung đích, có 30 byte dữ liệu. Không sử dụng dữ kiện của đối tượng tham chiếu. '+good,'Khung dự phòng có 10 byte dữ liệu. '+good,'Khung dự phòng có 10 byte dữ liệu. Không dùng số liệu của đối tượng dự phòng. '+good.replace('6 byte phụ trợ, ',''),good.replace('24 byte dữ liệu','24 byte dữ liệu và khung đích khác'), 'Khung Ethernet MAC có payload 50 byte. Tính kích thước MAC, không tính preamble và IFG?', 'Khung Ethernet MAC cổ điển không VLAN có payload 50 byte. Tính kích thước MAC, tính cả preamble và IFG?', 'Kênh không nhiễu có băng thông 50 kHz, 8 mức tín hiệu và S/N 3. Tính dung lượng kênh?', 'Kênh có nhiễu, H=50 kHz, S/N=3 dB. Tính dung lượng kênh?', 'Bộ mã cố định phát 250 kHz, mỗi ký hiệu chứa 3 bit. Tính tốc độ bit?', 'Bộ mã 4B5B có dữ liệu nguồn 7 bit, không thêm nhóm điều khiển. Tính chiều dài sau mã hóa 4B5B?', 'Đoạn RS-485 có số bộ thu 8, mỗi bộ 1/0 UL. Tính tổng tải đơn vị?', 'Ký tự UART có start 1 bit, data 8 bit, parity 2 bit, stop 1 bit. Tính chiều dài ký tự UART?', 'Khung Modbus RTU có phần dữ liệu 253 byte, gồm địa chỉ, mã hàm và CRC. Tính chiều dài bản tin RTU?']
  for s in bad:check(s,o,None)
  for s2, choices in [
   ('Khung Ethernet MAC có payload 50 byte. Tính kích thước MAC, không tính preamble và IFG?', ['68 byte','64 byte','72 byte','50 byte']),
   ('Khung Ethernet MAC cổ điển không VLAN có payload 50 byte. Tính kích thước MAC, tính cả preamble và IFG?', ['68 byte','76 byte','88 byte','50 byte']),
   ('Kênh không nhiễu có băng thông 50 kHz, 8 mức tín hiệu và S/N 3. Tính dung lượng kênh?', ['300 kbit/s','100 kbit/s','50 kbit/s','400 kbit/s']),
   ('Kênh có nhiễu, H=50 kHz, S/N=3 dB. Tính dung lượng kênh?', ['100 kbit/s','50 kbit/s','150 kbit/s','300 kbit/s']),
   ('Bộ mã cố định phát 250 kHz, mỗi ký hiệu chứa 3 bit. Tính tốc độ bit?', ['750 kbit/s','500 kbit/s','250 kbit/s','1000 kbit/s']),
   ('Ký tự UART có start 1 bit, data 8 bit, parity 2 bit, stop 1 bit. Tính chiều dài ký tự UART?', ['12 bit','11 bit','10 bit','9 bit']),
   ('Khung Modbus RTU có phần dữ liệu 253 byte, gồm địa chỉ, mã hàm và CRC. Tính chiều dài bản tin RTU?', ['257 byte','256 byte','253 byte','260 byte']),
   ('Khung tham chiếu nối tiếp với khung đích, có 30 byte dữ liệu. Không sử dụng dữ kiện của đối tượng tham chiếu. '+good, o),
  ]:check(s2,choices,None)
  for o2 in [['1200 μs','1,2 ms','1300 μs','1400 μs'],['1201 μs','1300 μs','1400 μs','1500 μs'],['1200 μs','1 kbaud','1300 μs','1400 μs']]:check(good,o2,None)
  self.assertEqual(units.parse('0.125 μs','time')[0],F(1,8000000));self.assertEqual(units.parse('1/8 UL','load')[0],F(1,8));self.assertEqual(units.parse('4 byte','byte_count')[0],4)
  for x,sem in [('1.125 μs','time'),('10 kHz','symbol_rate'),('4 bit','byte_count'),('1/0 UL','load'),('2.5 bit/symbol','symbol_bits')]:
   with self.assertRaises(ValueError):units.parse(x,sem)
  print('V226_SEMANTIC_NEGATIVE',len(bad)+3+8)
if __name__=='__main__':unittest.main(verbosity=2)
