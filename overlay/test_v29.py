import unittest,sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import knowledge_engine as k
from decimal import Decimal as D
class Tests(unittest.TestCase):
 def q(self,s,a='0,5 μs',b='2 μs',**kw):return dict(question=s,question_type='single_choice',options={'A':a,'B':b},**kw)
 def test_period(self):self.assertEqual(k.candidate(self.q('Tốc độ bit 2 Mbit/s. Tính chu kỳ bit?'))['answer'],'A')
 def test_inverse(self):self.assertEqual(k.candidate(self.q('Chu kỳ bit 0,5 μs. Tính tốc độ bit?','2 Mbit/s','1 Mbit/s'))['answer'],'A')
 def test_clock_chain(self):self.assertEqual(k.candidate(self.q('Tần số nhịp 1 MHz; số bit mỗi nhịp 2 bit. Tính chu kỳ bit?'))['answer'],'A')
 def test_propagation_chain(self):
  r=k.candidate(self.q('Truyền một chiều; điện môi không từ tính; hằng số điện môi 4; chiều dài cáp 300 m. Tính thời gian lan truyền?','2 μs','4 μs'));self.assertEqual(r['answer'],'A');self.assertGreaterEqual(len(r['derivation']),5)
 def test_ratio(self):self.assertEqual(k.candidate(self.q('Truyền một chiều; điện môi không từ tính; hằng số điện môi 4; chiều dài cáp 300 m; tốc độ bit 2 Mbit/s. Tính tỷ số thời gian lan truyền trên chu kỳ bit?','4','2'))['answer'],'A')
 def test_table_chain(self):self.assertEqual(k.candidate(self.q('Cáp STP AWG 24; chiều dài 100 m. Tính điện trở của một dây?','17,8 Ω','35,6 Ω'))['answer'],'A')
 def test_table_lookup(self):self.assertEqual(k.candidate(self.q('Theo bảng 3.2, đường kính ngoài của sợi đơn chế độ là bao nhiêu?','125 μm','9 μm'))['answer'],'A')
 def test_missing_table_cell(self):self.assertNotEqual(k.candidate(self.q('Đường kính trong của sợi đa chế độ hệ số dốc là bao nhiêu?','50 μm','9 μm'))['status'],'solved')
 def test_missing_scope(self):self.assertNotEqual(k.candidate(self.q('Chiều dài cáp 300 m; vận tốc lan truyền tín hiệu 100 m/s. Tính thời gian lan truyền?','3 s','4 s'))['status'],'solved')
 def test_wrong_unit(self):self.assertNotEqual(k.candidate(self.q('Tốc độ bit 2 MHz. Tính chu kỳ bit?'))['status'],'solved')
 def test_duplicate_choice(self):self.assertNotEqual(k.candidate(self.q('Tốc độ bit 2 Mbit/s. Tính chu kỳ bit?','0,5 μs','500 ns'))['status'],'solved')
 def test_conflict(self):self.assertEqual(k.candidate(self.q('Tốc độ bit 2 Mbit/s; chu kỳ bit 2 μs. Tính chu kỳ bit?'))['status'],'conflict')
 def test_negative(self):self.assertNotEqual(k.candidate(self.q('Tốc độ bit 2 Mbit/s. Tính chu kỳ bit không đúng?'))['status'],'solved')
 def test_description(self):self.assertNotEqual(k.candidate(self.q('Tốc độ bit 2 Mbit/s. Tính chu kỳ bit?',description='Theo hình'))['status'],'solved')
 def test_no_approx(self):self.assertNotEqual(k.candidate(self.q('Tốc độ bit 2 Mbit/s. Tính chu kỳ bit?','0,51 μs','2 μs'))['status'],'solved')
 def test_cycle(self):self.assertEqual(k.STORE.solve('bit_period',{'one_bit':k.STORE.fact('definition','one_bit')[0]})[0],'incomplete')
 def test_disabled_bank(self):self.assertNotEqual(k.candidate(self.q('Cáp STP AWG 24; chiều dài 100 m. Tính điện trở của một dây?','17,8 Ω','35,6 Ω'),facts=False)['status'],'solved')
 def test_registry_bad_dimension(self):
  records=json.loads(Path(k.__file__).with_name('knowledge.json').read_text());records[0]['dimension']='length'
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'k.json';p.write_text(json.dumps(records));self.assertRaises(ValueError,k.Store,p)
 def test_natural_new_values(self):self.assertEqual(k.candidate(self.q('Một đường truyền số hoạt động ở tốc độ 250 kbit/s. Mỗi bit kéo dài bao lâu?','4 μs','2 μs'))['answer'],'A')
 def test_number_locale(self):
  self.assertEqual(k.quantity('1.000 m')[1],D(1000));self.assertEqual(k.quantity('0.125 m')[1],D('.125'));self.assertRaises(ValueError,k.quantity,'1.234 m')
 def test_can_new_ids(self):
  q=self.q('Hai nút CAN gửi đồng thời hai khung chuẩn có id 0x300 và 0x100. Biết bit trội là 0, nút nào thắng phân xử?','Nút có ID 0x300','Nút có ID 0x100');self.assertEqual(k.candidate(q)['answer'],'B')
  q['question']=q['question'].replace('khung chuẩn','khung mở rộng');self.assertNotEqual(k.candidate(q)['status'],'solved')
 def test_can_negation(self):
  q=self.q('Hai nút CAN gửi đồng thời hai khung chuẩn có id 0x300 và 0x100. Biết bit trội là 0, nút nào không thắng phân xử?','Nút có ID 0x300','Nút có ID 0x100');self.assertNotEqual(k.candidate(q)['status'],'solved')
 def test_profibus_variant(self):
  q=self.q('Trong PROFIBUS trên cáp STP loại A, tốc độ truyền là 500 kbit/s. Có 2 bộ lặp mắc nối tiếp, tạo thành 3 đoạn mạng. Giả sử mỗi đoạn đạt chiều dài tối đa theo Bảng 4.1, tổng chiều dài các đoạn là bao nhiêu?','1200 m','400 m');self.assertEqual(k.candidate(q)['answer'],'A');self.assertNotEqual(k.candidate(q,formula=False)['status'],'solved');q['question']=q['question'].replace('3 đoạn','4 đoạn');self.assertNotEqual(k.candidate(q)['status'],'solved')
 def test_multi_table(self):
  q={'question':'Theo bảng 3.2, các cặp loại sợi–đường kính ngoài nào đúng?','question_type':'multi_answer','options':{'A':'Đơn chế độ — 125 μm','B':'Đa chế độ hệ số bước — 250 μm','C':'Đa chế độ hệ số dốc — 250 μm','D':'Đơn chế độ — 9 μm'}};self.assertEqual(k.candidate(q)['answer'],'A,B')
 def test_tf_rule(self):
  q={'question':'Tần số lớn nhất của tín hiệu RZ không bằng tần số nhịp bus theo giáo trình.','question_type':'true_false','options':{'A':'Sai','B':'Đúng'}};self.assertEqual(k.candidate(q)['answer'],'False')
 def test_overlay_mock(self):
  import threading,types,v29_overlay
  from ai4industry import engine
  C=engine.AI4Industry;old=C.predict_with_trace;init=C.__init__
  try:
   def baseline(self,q):return {'answer':'B','seconds':.1,'valid':True}
   C.predict_with_trace=baseline
   v29_overlay.install('v29_shadow')
   obj=C.__new__(C);obj.config={'calculation_engine':True,'request_budget_seconds':75};q=self.q('Tốc độ bit 2 Mbit/s. Tính chu kỳ bit?');r=obj.predict_with_trace(q);self.assertEqual(r['answer'],'B');self.assertEqual(r['v29']['answer'],'A')
   C.predict_with_trace=baseline;C.__init__=init;v29_overlay.install('v29_combined')
   cuda=types.SimpleNamespace(synchronize=lambda:None,reset_peak_memory_stats=lambda:None,max_memory_allocated=lambda:0,max_memory_reserved=lambda:0)
   obj.torch=types.SimpleNamespace(cuda=cuda);obj._lock=threading.Lock();obj.gpu='mock';obj.precision='nf4-fp16';obj.vision_resolution='fixed512'
   r=obj.predict_with_trace(q);self.assertEqual(r['answer'],'A');self.assertEqual(r['retrieval_seconds'],0);self.assertEqual(r['attempts'],[])
   self.assertEqual(obj.predict_with_trace(self.q('Một câu không hỗ trợ?'))['answer'],'B')
  finally:C.predict_with_trace=old;C.__init__=init
if __name__=='__main__':unittest.main(verbosity=2)
