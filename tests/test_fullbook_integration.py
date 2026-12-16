"""Independent typed-input and runtime bridge checks. No holdout or training data."""
import os,sys,unittest,json,tempfile,hashlib,importlib.util,copy
from pathlib import Path
from fractions import Fraction as F
if os.getenv('AI4I_FIXTURE')=='1':import test_reliability_v224
from fullbook import bridge as b
from fullbook.graph import execute,REQUIRED
from fullbook.typed_routes import probe,SPECS
from fullbook.knowledge_api import table_cell,fact_evidence,diagram_evidence

EMPTY={'matched_blocks':frozenset(),'mismatched_blocks':frozenset(),'matched_assets':frozenset(),'conflicting_assets':frozenset(),'runtime_block_count':0}
def q(s):return {'question':s,'question_type':'single_choice','options':dict(zip('ABCD',['1','2','3','4']))}
def raw(s):return 'Câu 8. (Chọn 1 đáp án)\n'+s+'\nA. 1\nB. 2\nC. 3\nD. 4'

class FullBook(unittest.TestCase):
 def test_inventory_integrity(self):
  self.assertEqual(b.verify_bank()['files'],162)
  self.assertEqual(len(b.blocks()),1630)
  self.assertEqual(len(b.load('formula_registry.json')),82)
  self.assertEqual(len(b.load('table_inventory.json')),54)
  self.assertEqual(len(b.load('diagram_inventory.json')),187)
  self.assertEqual(len(b.load('fact_bank.json')),161)
  self.assertEqual(len(b.load('rule_bank.json')),37)
  self.assertEqual(len(b.load('protocol_bank.json')),18)
 def test_graphs(self):
  cases=[('frame_plus_propagation',{'payload':[23,'byte'],'overhead':[7,'byte'],'rate':[250,'kbit/s'],'length':[1,'km'],'speed':[2e8,'m/s'],'other_delay':[10,'us']},'total_seconds',.000975),
   ('dielectric_propagation',{'length':[90,'m'],'epsilon':[9,'1']},'delay_seconds',9e-7),
   ('snr_db_capacity',{'bandwidth':[30,'kHz'],'snr_db':[10,'dB']},'capacity_bps',103782.94855911893),
   ('modbus_rtu_wire_time',{'data_bytes':9,'start':1,'data':8,'parity':1,'stop':1,'rate':[19200,'bit/s']},'tx_seconds',143/19200),
   ('interbus_wire_time',{'payload_bytes':8,'rate':[500,'kbit/s']},'tx_seconds',182/500000),
   ('ethernet_wire_time',{'payload_bytes':20,'preamble_overhead':[8,'byte'],'rate':[10,'Mbit/s']},'tx_seconds',576/10000000),
   ('bus_polling_deadline',{'stations':3,'request_time':[40,'us'],'response_time':[70,'us'],'other_per_station':[5,'us'],'fixed_time':[10,'us']},'cycle_seconds',355e-6)]
  for plan,args,key,want in cases:
   with self.subTest(plan=plan):
    result=execute(plan,args,REQUIRED[plan]);self.assertAlmostEqual(result['outputs'][key]['value'],want,places=9);self.assertFalse(result['automatic_answer_allowed'])
    for a,c in [(args,()),({**args,'extra':1},REQUIRED[plan])]:
     with self.assertRaises(ValueError):execute(plan,a,c)
  with self.assertRaises(ValueError):execute('mbp_power_and_length',{},())
 def test_raw_typed_families(self):
  cases=[('Theo tốc độ bit theo nhịp, f = 15 kHz; n = 4. Tính tốc độ bit?',60000),
    ('Theo chu kỳ bit, v = 2 Mbit/s. Tính thời gian bit?',.5e-6),
    ('Theo thời gian phát khung, dữ liệu = 22 byte; phụ trợ = 11 byte; v = 400 kbit/s. Tính thời gian phát khung?',.00066),
    ('Theo lan truyền một chiều, l = 300 m; u = 2×10^8 m/s. Tính thời gian lan truyền?',1.5e-6),
    ('Theo lan truyền trong điện môi, l = 100 m; ε = 9. Tính thời gian lan truyền?',1e-6),
    ('Theo Nyquist cho kênh không nhiễu, H = 35 kHz; X = 16. Tính tốc độ bit tối đa?',280000),
    ('Theo Shannon cho kênh có nhiễu, H = 35 kHz; S/N = 15. Tính tốc độ bit tối đa?',140000),
    ('Theo tỉ lệ bit lỗi, số bit lỗi = 7; tổng số bit = 10000. Tính BER?',.0007),
    ('Theo tỉ lệ lỗi còn lại, số khung lỗi không phát hiện = 3; tổng số khung = 2000. Tính R?',.0015),
    ('Theo MTBF khi truyền liên tục, n = 180 bit; v = 200 kbit/s; R = 2×10^-8. Tính MTBF?',45000),
    ('Theo khoảng cách Hamming, a = 01010; b = 11001. Tính HD?',3),
    ('Theo parity chẵn, dữ liệu = 01010. Tính bit parity?',0),
    ('Theo parity lẻ, dữ liệu = 01010. Tính bit parity?',1),
    ('Theo CRC chia đa thức GF(2), dữ liệu = 1011; G = 1011. Tính CRC?','000'),
    ('Theo LRC Modbus ASCII, dữ liệu hex = 01 03 10. Tính LRC?','EC'),
    ('Theo tải RS-485, số thiết bị = 20; tải mỗi thiết bị = 0,5 UL. Tính tổng tải?',10),
    ('Theo điện trở song song giống nhau, R = 120 Ω; số nhánh = 3. Tính điện trở tương đương?',40),
    ('Theo Ethernet MAC không VLAN, số byte dữ liệu = 50. Tính số byte khung MAC?',68),
    ('Theo điện áp chế độ chung, V_OS = 1 V; V_NOISE = 200 mV; V_GPD = -0,1 V. Tính V_CM?',1.1),
    ('Theo UART với định dạng ký tự tường minh, bit đầu = 1; bit dữ liệu = 7; bit parity = 1; bit cuối = 2. Tính số bit mỗi ký tự?',11),
    ('Theo CAN cổ điển không nhồi bit không IFS, số byte dữ liệu = 2; số bit trường phân xử = 12. Tính số bit khung?',60),
    ('Theo Modbus RTU không khoảng lặng, số byte dữ liệu = 8. Tính số byte khung?',12),
    ('Theo Modbus ASCII, số byte dữ liệu = 8. Tính số ký tự khung?',25),
    ('Theo INTERBUS lớp 2, số byte dữ liệu = 12. Tính số byte khung?',18),
    ('Theo Foundation Fieldbus DLL, số byte dữ liệu sử dụng = 12. Tính số byte khung DLL?',24),
    ('Theo AS-i một lượt trao đổi, số bit khoảng nghỉ = 4; T_B = 6 us. Tính thời gian trao đổi?',.00015),
    ('Theo hệ số vận tốc trong điện môi, ε = 9. Tính k?',1/3),
    ('Theo lan truyền xấp xỉ 2e8 m/s, l = 340 m. Tính thời gian lan truyền?',1.7e-6),
    ('Theo tổng trễ tuần tự cùng tuyến, thời gian phát khung = 80 us; thời gian lan truyền = 4 us; trễ khác = 10 us. Tính tổng thời gian?',94e-6),
    ('Theo SNR dB theo tỉ số công suất, SNR = 30 dB. Tính tỉ số tuyến tính?',1000),
    ('Theo CSMA/CD bus dùng chung không trễ lặp, n = 200 bit; v = 10 Mbit/s; l = 300 m; u = 2×10^8 m/s. Tính đủ điều kiện?',True),
    ('Theo CSMA/CA theo giáo trình không trễ lặp, v = 1 Mbit/s; l = 200 m; u = 2×10^8 m/s. Tính đủ điều kiện?',False),
    ('Theo hiệu suất truyền dữ liệu với lỗi bit độc lập, m = 6; n = 8; p = 0. Tính E?',.75),
    ('Theo khả năng phát hiện lỗi Hamming, HD = 8. Tính số bit lỗi chắc chắn phát hiện được?',7),
    ('Theo parity hai chiều chẵn, ma trận = 01 / 11. Tính ma trận kết quả?',['011','110','101']),
    ('Theo kích thước parity hai chiều, số hàng = 4; số cột = 6. Tính tổng số bit?',35),
    ('Theo kiểm tra CRC chia đa thức GF(2), bức điện nhận = 1011; G = 1011. Tính phần dư bằng 0?',True),
    ('Theo nhồi bit 0 sau chuỗi bit 1, dãy bit = 111111; n = 3. Tính dãy bit sau nhồi?','11101110'),
    ('Theo nhồi bit CAN trong đoạn được nhồi, dãy bit = 111110. Tính dãy bit sau nhồi?','1111100'),
    ('Theo tổng dòng MBP có dự trữ tường minh, số trạm = 4; dòng mỗi trạm = 12 mA; dự trữ = 9 mA. Tính tổng dòng?',.057),
    ('Theo Modbus RTU khoảng lặng ba phẩy năm ký tự, số bit mỗi ký tự = 10; v = 9600 bit/s. Tính khoảng lặng?',35/9600),
    ('Theo chu kỳ AS-i với độ dài trao đổi tường minh, số lượt trao đổi = 10; số bit mỗi lượt = 26; T_B = 6 us. Tính tổng thời gian?',.00156),
    ('Theo chu kỳ polling tuần tự, số trạm = 4; thời gian yêu cầu = 30 us; thời gian trả lời = 50 us; trễ khác mỗi trạm = 10 us; trễ cố định = 20 us. Tính chu kỳ polling?',.00038),
    ('Theo hiệu suất Ethernet CSMA/CD lý tưởng, số khe tranh chấp = 2; v = 10 Mbit/s; l = 100 m; u = 2×10^8 m/s; n = 500 bit. Tính hiệu suất?',1/1.04),
    ('Theo BEB Ethernet sau xung đột, số lần xung đột = 8. Tính số khe chờ tối đa?',255),
    ('Theo padding Ethernet MAC không VLAN, số byte dữ liệu = 20. Tính số byte đệm?',26),
    ('Theo không gian địa chỉ với toàn bộ mã được dùng, số bit địa chỉ = 10. Tính số địa chỉ?',1024),
    ('Theo mã hóa 4B5B đủ nhóm, số bit dữ liệu = 28. Tính số bit sau mã hóa?',35),
    ('Theo INTERBUS lớp 1 theo giáo trình, số byte lớp 2 = 15. Tính số bit truyền?',195),
    ('Theo hiệu suất sử dụng bus, thời gian hữu ích = 2 ms; tổng thời gian = 5 ms. Tính hiệu suất?',.4)]
  self.assertEqual(len(cases),len(SPECS));self.assertTrue({s[0] for s in SPECS.values()}<={r['id'] for r in b.load('formula_registry.json') if r['status']=='reference_tested'})
  for s,want in cases:
   with self.subTest(s=s):
    got=probe(q(s));self.assertIsNotNone(got);self.assertFalse(got['automatic_answer_allowed'])
    if isinstance(want,(str,list,bool)):self.assertEqual(got['result'],want)
    else:self.assertAlmostEqual(got['result'],want,places=9)
    self.assertTrue(got['slot_spans'])
    # Option permutation or arbitrary values cannot change the typed calculation.
    self.assertEqual(probe({**q(s),'options':{'A':'999','B':'-1'}}),got)
 def test_raw_rejections(self):
  s='Theo Nyquist cho kênh không nhiễu, H = 35 kHz; X = 16. Tính tốc độ bit tối đa?'
  self.assertIsNone(probe(q(s.replace('không nhiễu','có nhiễu'))));self.assertIsNone(probe(q(s.replace('tốc độ bit tối đa','chu kỳ bit'))))
  for bad in [s.replace('35 kHz','35 KHz'),s.replace('35 kHz','35 kbit/s'),s.replace('X = 16','X = 1'),s.replace('X = 16','X = 16; S/N = 7'),s.replace('X = 16','X = 16; H = 35 kHz'),s.replace('35 kHz','1,234 kHz'),s.replace('X = 16','X = 1.6')]:
   with self.assertRaises(ValueError):probe(q(bad))
  self.assertIsNone(probe({**q(s),'question_type':'multi_answer'}))
 def test_timing_bridge(self):
  s='Một đường truyền 320 kbit/s gửi khung chứa 31 byte dữ liệu và 9 byte phụ trợ, không có khoảng nghỉ. Nhận định nào đúng?'
  x=b.timing_probe(q(s));self.assertEqual(x['exact_fraction'],'1/1000')
  s='Mạng điểm-điểm dài 2000 m, vận tốc lan truyền giả định 2x10^8 m/s, tốc độ bit 1000 kbit/s. Khung 90 bit; bỏ qua các trễ khác. Tính thời gian từ phát bit đầu tới nhận bit cuối.'
  x=b.timing_probe(q(s));self.assertEqual(x['exact_fraction'],'1/10000');self.assertEqual(x['candidate_id'],'frame_plus_propagation')
 def test_trace_reuse(self):
  t={'record':'nyquist','target':'capacity','inputs':{'bandwidth':'35000','signal_levels':'16'},'value':'280000'}
  a=b.compare_trace([t]);self.assertTrue(a[0]['agreement']);self.assertFalse(a[0]['automatic_answer_allowed']);self.assertFalse(b.compare_trace([{**t,'inverse':True}]))
  t={'record':'serialization','target':'transmission_time','inputs':{'bit_count':'400','bit_rate':'1000000'},'value':'0.0004'}
  self.assertTrue(b.compare_trace([t])[0]['agreement']);self.assertFalse(b.compare_trace([{**t,'value':'0.0005'}])[0]['agreement'])
 def test_evidence_and_no_override(self):
  # Exact coordinates and source conditions; no inference from empty cells.
  self.assertFalse(table_cell('table_b00876',1,3)['automatic_answer_allowed']);self.assertFalse(fact_evidence('RS-485','segment load limit')[0]['automatic_answer_allowed']);self.assertFalse(diagram_evidence('fig_3_11')['automatic_answer_allowed'])
  z=b.evidence_lookup('Theo Bảng 4.1 và Hình 3.11, PROFIBUS có gì?',EMPTY)
  self.assertIn('table',{x['kind'] for x in z});self.assertIn('diagram',{x['kind'] for x in z});self.assertIn('protocol',{x['kind'] for x in z});self.assertTrue(all(x['binding']=='handoff_only_unbound' for x in z))
  baseline={'answer':'C','valid':True,'method':'primary','v29':{'status':'unsupported'}};before=copy.deepcopy(baseline)
  r=b.shadow(raw('Theo Nyquist cho kênh không nhiễu, H = 35 kHz; X = 16. Tính tốc độ bit tối đa?'),baseline,EMPTY)
  self.assertEqual(baseline,before);self.assertTrue(r['formula_checks']);self.assertFalse(r['automatic_answer_allowed']);self.assertNotIn('answer',r)
  r=b.shadow('bad input',baseline,EMPTY);self.assertIn('reject_reason',r);self.assertEqual(baseline,before)
 def test_source_binding(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);p=d/'D1_draft/blocks.jsonl';p.parent.mkdir();row=next(iter(b.blocks().values()));p.write_text(json.dumps({'id':row['block_id'],'text':row['text'],'pdf_pages':row['pdf_pages']})+'\n')
   (d/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}));result=b.runtime_binding(str(d));self.assertIn(row['block_id'],result['matched_blocks']);self.assertFalse(result['matched_assets'])
   # A different runtime ID is bound only with unique exact text, page and heading.
   p.write_text(json.dumps({'id':'runtime_new_id','text':row['text'],'pdf_pages':row['pdf_pages'],'heading_path':row['heading_path']})+'\n');(d/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}));b.runtime_binding.cache_clear();result=b.runtime_binding(str(d));self.assertIn((row['block_id'],'runtime_new_id'),result['remapped_blocks'])
 @unittest.skipIf(os.getenv('AI4I_FIXTURE')=='1','real runtime unavailable')
 def test_real_runtime_binding_when_available(self):
  from ai4industry.runtime import ROOT
  r=b.runtime_binding(str(ROOT));print('FULLBOOK_RUNTIME_BINDING',b.binding_summary(r),flush=True)
  # Missing old-source files do not make unreviewed evidence authoritative.
  self.assertIsInstance(r['matched_blocks'],frozenset)

if __name__=='__main__':unittest.main(verbosity=2)
