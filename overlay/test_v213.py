import unittest,subprocess,sys,os,time
from pathlib import Path
import v213_overlay as o,calc_v213 as c
from competition_v213 import session
from ai4industry import policy

def q(s,opts=('a','b','c','d'),kind='single_choice',desc=None):return dict(question=s,options=dict(zip('ABCD',opts)),question_type=kind,description=desc)
class Tests(unittest.TestCase):
 def test_direct_tf(self):self.assertTrue(o.direct_eligible(q('Ethernet sử dụng cơ chế truy nhập phân tán.',('Đúng','Sai'),'true_false'),'R1',False))
 def test_tf_negative(self):self.assertFalse(o.direct_eligible(q('Ethernet không thể truyền dữ liệu.',('Đúng','Sai'),'true_false'),'R1',False))
 def test_tf_numeric(self):self.assertFalse(o.direct_eligible(q('Ethernet có tốc độ 10 Mbit/s.',('Đúng','Sai'),'true_false'),'R1',False))
 def test_tf_quantifier(self):self.assertFalse(o.direct_eligible(q('Mọi mạng đều có giao thức.',('Đúng','Sai'),'true_false'),'R1',False))
 def test_direct_sc(self):self.assertTrue(o.direct_eligible(q('Giao thức nào được dùng để truyền thông công nghiệp?'),'R1',False))
 def test_direct_visual(self):self.assertFalse(o.direct_eligible(q('Giao thức nào được dùng?'),'R1',True))
 def test_direct_desc(self):self.assertFalse(o.direct_eligible(q('Giao thức nào được dùng?',desc='x'),'R1',False))
 def test_direct_calc(self):self.assertFalse(o.direct_eligible(q('Giao thức nào được dùng?'),'CALC',False))
 def test_direct_ma(self):self.assertFalse(o.direct_eligible(q('Giao thức nào được dùng?',kind='multi_answer'),'R1',False))
 def test_direct_negative(self):self.assertFalse(o.direct_eligible(q('Giao thức nào không đúng?'),'R1',False))
 def test_direct_duplicates(self):self.assertFalse(o.direct_eligible(q('Giao thức nào được dùng?',('a','a','c','d')),'R1',False))
 def test_short(self):self.assertTrue(o.short_eligible(q('Vì sao dùng giao thức này?'),'R1',False))
 def test_short_vision(self):self.assertFalse(o.short_eligible(q('Giao thức nào?'),'R1',True))
 def test_short_calc(self):self.assertFalse(o.short_eligible(q('Giao thức nào?'),'CALC',False))
 def ans(self,s,opts,a):self.assertEqual(c.candidate(q(s,opts)).get('answer'),a)
 def test_bit_period(self):self.ans('Một mạng có tốc độ truyền 8 Mbit/s. Tính thời gian một bit?',['1 μs','125 ns','2 μs','4 μs'],'B')
 def test_serial(self):self.ans('Tốc độ bit là 4 Mbit/s, khung dài 200 byte. Tính thời gian truyền toàn bộ khung?',['400 μs','200 μs','800 μs','4 ms'],'A')
 def test_clock(self):self.ans('Tốc độ bit là 8 Mbit/s, mỗi nhịp truyền 4 bit. Tính tần số nhịp?',['1 MHz','2 MHz','3 MHz','4 MHz'],'B')
 def test_speed(self):self.ans('Cáp dài 400 m, thời gian lan truyền một chiều là 2 μs. Tính vận tốc lan truyền?',['100000000 m/s','150000000 m/s','200000000 m/s','300000000 m/s'],'C')
 def test_ratio(self):self.ans('Cáp dài 400 m, vận tốc lan truyền là 200000000 m/s, tốc độ bit là 4 Mbit/s. Tính tỷ số thời gian lan truyền trên chu kỳ bit?',['1','2','4','8'],'D')
 def test_factor(self):self.ans('Môi trường không từ tính có hằng số điện môi là 4. Tính hệ số vận tốc?',['0,25','0,5','1','2'],'B')
 def test_epsilon(self):self.ans('Điện môi không từ tính có hệ số vận tốc là 0,5. Tính hằng số điện môi?',['1','2','4','8'],'C')
 def test_asi(self):self.ans('Bus AS-i gửi 10 bức điện ban đầu, gửi lại 2 bức điện, mỗi bức điện dài 25 bit, chu kỳ bit là 6 μs. Tính chu kỳ bus AS-i?',['1,8 ms','2,5 ms','3 ms','4 ms'],'A')
 def test_mtbf(self):self.ans('Đường truyền truyền liên tục với tốc độ 2 kbit/s, mỗi bức điện dài 120 bit, tỷ lệ lỗi còn lại là 0,01%. Tính MTBF?',['100 s','200 s','600 s','1200 s'],'C')
 def test_ambiguous(self):self.assertNotEqual(c.candidate(q('Một mạng có tốc độ truyền 8 Mbit/s. Tính thời gian một bit?',['125 ns','0,125 μs','2 μs','4 μs']))['status'],'solved')
 def test_extra(self):self.assertNotEqual(c.candidate(q('Một mạng có tốc độ truyền 8 Mbit/s nhưng có overhead. Tính thời gian một bit?',['1 μs','125 ns','2 μs','4 μs']))['status'],'solved')
 def test_wrong_unit(self):self.assertNotEqual(c.candidate(q('Một mạng có tốc độ truyền 8 MB/s. Tính thời gian một bit?',['1 μs','125 ns','2 μs','4 μs']))['status'],'solved')
 def test_persistent(self):
  class Fake:
   def __init__(self):self.calls=[]
   def predict_raw_with_trace(self,s,**kw):self.calls.append((s,kw));return {'valid':True,'answer':'B','seconds':.1}
  f=Fake();inp=iter(['sc one','ma two','/exit']);out=[];session(f,read=lambda _:next(inp),write=lambda s,**kw:out.append(s),guard_kwargs={'tii_mode':'guard'});self.assertEqual(len(f.calls),2);self.assertEqual(len(out),2);self.assertEqual(f.calls[1][1]['tii_mode'],'guard')
 def test_profile(self):
  class Fake:
   def numel(self):return 1
  t=o.TokenTiming();t.put(Fake());t.put(Fake());t.put(Fake());self.assertEqual(t.result()['profile_tokens'],2);self.assertIsNotNone(t.result()['ttft_seconds'])
 def test_install_all(self):
  for mode in o.MODES:
   subprocess.run([sys.executable,'-c','import v213_overlay as o; o.install(sys.argv[1])'.replace('import v213_overlay','import sys; import v213_overlay'),mode],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':unittest.main(verbosity=2)
