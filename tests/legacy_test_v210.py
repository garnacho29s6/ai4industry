import unittest,sys,os,copy,json
sys.path.insert(0,os.getcwd())
from decimal import Decimal as D
import calc_v210 as c
import v210_overlay as o

def q(s,opts=None,kind='single_choice'):
 return dict(question=s,description='',question_type=kind,options=opts or {'A':'1 Mbit/s','B':'4 Mbit/s','C':'8 Mbit/s','D':'2 Mbit/s'})
class Tests(unittest.TestCase):
 def test_nyquist(self):
  self.assertEqual(c.candidate(q('Theo Nyquist, H = 1 MHz; X = 4. Tính tốc độ bit tối đa?'))['answer'],'B')
 def test_inverse(self):
  self.assertEqual(c.candidate(q('Theo Nyquist, C = 8 Mbit/s; X = 4. Tính H?',{'A':'2 MHz','B':'1 MHz','C':'4 MHz','D':'8 MHz'}))['answer'],'A')
 def test_shannon(self):
  self.assertEqual(c.candidate(q('Theo Shannon, H = 2 MHz; S/N = 15. Tính C?'))['answer'],'C')
 def test_db_reject(self):
  self.assertNotEqual(c.candidate(q('Theo Shannon, H = 2 MHz; S/N = 15 dB. Tính C?'))['status'],'solved')
 def test_duplicate(self):
  self.assertNotEqual(c.candidate(q('Theo Nyquist, H = 1 MHz; H = 2 MHz; X = 4. Tính C?'))['status'],'solved')
 def test_missing(self):
  self.assertNotEqual(c.candidate(q('Theo Nyquist, X = 4. Tính C?'))['status'],'solved')
 def test_bad_unit(self):
  self.assertNotEqual(c.candidate(q('Theo Nyquist, H = 1 Mbit/s; X = 4. Tính C?'))['status'],'solved')
 def test_bad_level(self):
  self.assertIsNone(c.compute('nyquist',{'bandwidth':D(1),'signal_levels':D('2.5')}))
 def test_efficiency(self):
  self.assertEqual(c.candidate(q('Theo hiệu suất truyền dữ liệu, m = 12 bit; n = 16 bit; p = 0. Tính E?',{'A':'75%','B':'50%','C':'25%','D':'100%'}))['answer'],'A')
 def test_efficiency_invalid(self):
  self.assertIsNone(c.compute('data_efficiency',{'payload_bits':D(16),'frame_bits':D(12),'bit_error_rate':D(0)}))
 def test_signed(self):
  self.assertEqual(c.candidate(q('Theo điện áp chế độ chung, V_OS = -2 V; V_NOISE = 1 V; V_GPD = 0,5 V. Tính V_CM?',{'A':'-0,5 V','B':'0,5 V','C':'3,5 V','D':'-3,5 V'}))['answer'],'A')
 def test_inverse_voltage(self):
  self.assertEqual(c.compute('common_mode',{'common_mode_voltage':D(4),'offset_voltage':D(2),'noise_voltage':D(-1)},'ground_difference'),D(3))
 def test_ethernet(self):
  self.assertEqual(c.compute('ethernet_efficiency',{'contention_slots':D(1),'bit_rate':D(1000000),'distance':D(100),'signal_speed':D(200000000),'frame_bits':D(1)}),D('.5'))
 def test_beb_cap(self):
  self.assertEqual(c.compute('beb',{'collision_count':D(14)}),D(1023))
 def test_beb_abort(self):
  self.assertIsNone(c.compute('beb',{'collision_count':D(16)}))
 def test_symbol_conflict(self):
  self.assertIsNone(c.resolve_symbol('n'));self.assertIsNone(c.resolve_symbol('c'));self.assertEqual(c.resolve_symbol('c','ethernet_efficiency'),('signal_speed','speed'))
 def test_fact(self):
  self.assertEqual(c.candidate(q('Theo BEB, sau bao nhiêu lần xung đột liên tiếp các trạm coi là lỗi hệ thống?',{'A':'8','B':'10','C':'16','D':'32'}))['answer'],'C')
 def test_no_nearest(self):
  self.assertNotEqual(c.candidate(q('Theo Nyquist, H = 1 MHz; X = 4. Tính C?',{'A':'3,9 Mbit/s','B':'4,1 Mbit/s','C':'1 Mbit/s','D':'2 Mbit/s'}))['status'],'solved')
 def test_direct(self):
  self.assertTrue(o.direct_eligible(q('TCP viết tắt của gì?'),'R1'));self.assertFalse(o.direct_eligible(q('TCP không thuộc lớp nào?'),'R1'));self.assertFalse(o.direct_eligible(q('TCP thuộc lớp nào?'),'CALC'));self.assertFalse(o.direct_eligible(q('TCP thuộc lớp nào?'),'R1',True))
 def test_consistency(self):
  z=q('Mệnh đề?',{'A':'Đúng','B':'Sai'},'true_false');self.assertTrue(o.contradiction('Sai. Lý do.\nFINAL: True',z));self.assertFalse(o.contradiction('Sai. Lý do.\nFINAL: False',z))
 def test_early(self):
  self.assertTrue(o.first_complete('FINAL: B\n',q('Câu?'),'R3',lambda *x:False));self.assertFalse(o.first_complete('FINAL: B',q('Câu?'),'R3',lambda *x:False))
if __name__=='__main__':unittest.main(verbosity=2)
