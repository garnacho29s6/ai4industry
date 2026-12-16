import unittest,time,sys,subprocess,os
from pathlib import Path
import calc_v212 as c
import v212_overlay as o
from ai4industry import policy

def q(s,options=('a','b','c','d'),kind='single_choice',desc=''):
 return dict(question=s,description=desc,question_type=kind,options=dict(zip('ABCD',options)))
class Calc(unittest.TestCase):
 def ans(self,s,opts,a):self.assertEqual(c.candidate(q(s,opts)).get('answer'),a)
 def no(self,s,opts):self.assertNotEqual(c.candidate(q(s,opts))['status'],'solved')
 def test_period(self):self.ans('Mạng hoạt động ở tốc độ 4 Mbit/s. Tính chu kỳ bit?',['1 μs','250 ns','2 μs','4 μs'],'B')
 def test_rate(self):self.ans('Cho chu kỳ bit là 2 μs. Xác định tốc độ bit?',['1 Mbit/s','500 kbit/s','2 Mbit/s','4 Mbit/s'],'B')
 def test_clock(self):self.ans('Tần số nhịp là 3 MHz và mỗi nhịp truyền 2 bit. Tính tốc độ bit?',['1 Mbit/s','2 Mbit/s','6 Mbit/s','9 Mbit/s'],'C')
 def test_serial(self):self.ans('Khung gồm 80 byte được truyền ở tốc độ 2 Mbit/s. Tính thời gian truyền toàn bộ khung?',['40 μs','320 μs','640 μs','1 ms'],'B')
 def test_bits(self):self.ans('Cho thời gian phát bức điện là 3 ms và tốc độ bit là 4 kbit/s. Tính số bit bức điện?',['10 bit','12 bit','16 bit','20 bit'],'B')
 def test_prop(self):self.ans('Cáp dài 300 m, tín hiệu lan truyền với vận tốc 150000000 m/s. Tính thời gian lan truyền một chiều?',['1 μs','2 μs','3 μs','4 μs'],'B')
 def test_roundtrip(self):self.ans('Cáp dài 300 m, tín hiệu lan truyền với vận tốc 150000000 m/s. Tính thời gian lan truyền khứ hồi?',['1 μs','2 μs','3 μs','4 μs'],'D')
 def test_distance(self):self.ans('Cho thời gian lan truyền một chiều là 2 μs, vận tốc lan truyền là 150000000 m/s. Tính chiều dài cáp?',['100 m','200 m','300 m','400 m'],'C')
 def test_ratio(self):self.ans('Thời gian lan truyền một chiều là 3 μs và chu kỳ bit là 2 μs. Tính tỷ số thời gian lan truyền trên chu kỳ bit?',['0,5','1','1,5','2'],'C')
 def test_ber(self):self.ans('Đã truyền 4000 bit, trong đó có 12 bit bị lỗi. Tính tỷ lệ bit lỗi?',['0,3%','3%','0,03%','30%'],'A')
 def test_ber_inverse(self):self.ans('Tỷ lệ bit lỗi là 0,2% và tổng số bit được truyền là 5000 bit. Tính số bit lỗi?',['1 bit','2 bit','10 bit','20 bit'],'C')
 def test_residual(self):self.ans('Đã truyền 10000 bức điện, trong đó có 2 bức điện lỗi không phát hiện được. Tính tỷ lệ lỗi còn lại?',['0,02%','0,2%','2%','20%'],'A')
 def test_hd(self):self.ans('Cho khoảng cách Hamming là 7. Xác định số bit lỗi tối đa chắc chắn phát hiện được?',['3 bit','4 bit','5 bit','6 bit'],'D')
 def test_pad(self):self.ans('Khung Ethernet không VLAN có ô dữ liệu dài 22 byte. Tính số byte đệm cần thêm?',['22 byte','24 byte','46 byte','64 byte'],'B')
 def test_extra_condition(self):self.no('Mạng hoạt động ở tốc độ 4 Mbit/s nhưng có 10% overhead. Tính chu kỳ bit?',['1 μs','250 ns','2 μs','4 μs'])
 def test_wrong_unit(self):self.no('Mạng hoạt động ở tốc độ 4 MB/s. Tính chu kỳ bit?',['1 μs','250 ns','2 μs','4 μs'])
 def test_ambiguous_options(self):self.no('Mạng hoạt động ở tốc độ 4 Mbit/s. Tính chu kỳ bit?',['0,25 μs','250 ns','2 μs','4 μs'])
 def test_invalid_ber(self):self.no('Đã truyền 10 bit, trong đó có 12 bit bị lỗi. Tính tỷ lệ bit lỗi?',['0,3%','3%','0,03%','120%'])
 def test_no_approx(self):self.no('Mạng hoạt động ở tốc độ 4 Mbit/s. Tính chu kỳ bit?',['249 ns','251 ns','2 μs','4 μs'])
 def test_visual(self):self.assertEqual(c.candidate(q('Cho chu kỳ bit là 2 μs. Xác định tốc độ bit?',desc='Hình 1'))['status'],'unsupported')
 def test_no_implicit_vlan(self):self.no('Khung Ethernet có ô dữ liệu dài 22 byte. Tính số byte đệm cần thêm?',['22 byte','24 byte','46 byte','64 byte'])
class Router(unittest.TestCase):
 def test_positive(self):self.assertTrue(o.eligible(q('TCP thuộc tầng nào?'),'R1'))
 def test_wide(self):self.assertTrue(o.eligible(q('Giao thức này được dùng cho mục đích gì?',('truyền dữ liệu','định tuyến gói tin','phân giải tên miền','đồng bộ thời gian')),'R1',wide=True))
 def test_text(self):self.assertTrue(o.eligible(q('Trạm nào gửi bức điện?'),'R1',wide=True,text=True))
 def test_text_excluded(self):self.assertFalse(o.eligible(q('Trạm nào không gửi bức điện?'),'R1',wide=True,text=True))
 def test_negation(self):self.assertFalse(o.eligible(q('Giao thức nào không thuộc tầng vận chuyển?'),'R1',wide=True))
 def test_condition(self):self.assertFalse(o.eligible(q('Khi xảy ra lỗi, giao thức này có chức năng gì?'),'R1',wide=True))
 def test_visual(self):self.assertFalse(o.eligible(q('TCP thuộc tầng nào?'),'R1',True,True))
 def test_calc(self):self.assertFalse(o.eligible(q('TCP thuộc tầng nào?'),'CALC',wide=True))
 def test_ma(self):self.assertFalse(o.eligible(q('TCP thuộc tầng nào?',kind='multi_answer'),'R1',wide=True))
 def test_all_options(self):self.assertFalse(o.eligible(q('TCP thuộc tầng nào?',('a','b','c','Tất cả')),'R1',wide=True))
 def test_duplicate(self):self.assertFalse(o.eligible(q('TCP thuộc tầng nào?',('a','a','c','d')),'R1',wide=True))
 def test_digits(self):self.assertFalse(o.eligible(q('Giao thức IEEE 802.3 thuộc nhóm nào?'),'R1',wide=True))

# Each hook mode in a fresh process: global monkeypatches must never stack.
def hook(mode):
 from ai4industry import engine
 from ai4industry.policy import output_cap
 calls=[];responses=[]
 # Must use output_cap as a global, matching the real runtime.
 globals()['output_cap']=output_cap
 # Build mock using exact global lookup, not closure.
 ns={'output_cap':output_cap,'calls':calls,'responses':responses}
 exec("def generate(self,q,evidence,cond,deadline):\n cap=output_cap(cond,q);calls.append((cond,cap));raw,hit=responses.pop(0)\n return dict(raw=raw,condition=cond,input_tokens=100,output_tokens=4,visual_tokens=0,preprocess_seconds=.01,generation_seconds=.1,hit_max_new_tokens=hit)",ns)
 engine.AI4Industry._generate=ns['generate'];o.install(mode)
 sample=q('TCP thuộc tầng nào?');end=time.perf_counter()+60
 def invoke(question,evidence,cond,reply):
  calls.clear();responses[:]=reply
  r=engine.AI4Industry._generate(object(),question,evidence,cond,end)
  assert not responses,responses
  return r
 if mode=='v212_balanced':
  r=invoke(sample,{},'R1',[('FINAL: B',True)]);assert calls==[('R3',24)] and r['v212']['retry'] is None
  r=invoke(sample,{},'R1',[('not an answer',True),('Lý do.\nFINAL: B',False)]);assert calls==[('R3',24),('R1',output_cap('R1',sample))] and r['output_tokens']==8 and r['input_tokens']==200 and r['v212']['retry']=='invalid_direct'
  for cond,evidence,question in [('R1',{'images':['x']},sample),('CALC',{},sample),('OWC',{},q('Chọn?',kind='multi_answer')),('R1',{},q('Khi xảy ra lỗi, xử lý thế nào?')),('R3',{},sample)]:
   r=invoke(question,evidence,cond,[('FINAL: A',True)]);assert calls==[(cond,output_cap(cond,question))] and not r['v212']['direct'] and r['v212']['retry'] is None
 elif mode=='v212_budget128':
  r=invoke(sample,{},'R1',[('FINAL: B',True)]);assert calls==[('R1',128)] and r['v212']['retry'] is None
  r=invoke(sample,{},'R1',[('bad',True),('FINAL: B',False)]);assert calls==[('R1',128),('R1',output_cap('R1',sample))] and r['v212']['retry']=='invalid_budget128'
  r=invoke(sample,{'image':'x'},'R1',[('FINAL: B',False)]);assert calls==[('R1',output_cap('R1',sample))]
 elif mode=='v212_consistency':
  tf=q('Mệnh đề?',('Đúng','Sai'),kind='true_false');r=invoke(tf,{},'R1',[('Sai. Lý do.\nFINAL: True',False)]);assert len(calls)==1 and r['v212']['explicit_conflict']
 print('hook PASS',mode)
if __name__=='__main__':
 if len(sys.argv)>1:hook(sys.argv[1])
 else:
  class Hooks(unittest.TestCase):pass
  for mode in ('v212_balanced','v212_budget128','v212_consistency'):
   def run_hook(self,m=mode):subprocess.run([sys.executable,__file__,m],check=True)
   setattr(Hooks,'test_'+mode,run_hook)
  unittest.main(verbosity=2)
