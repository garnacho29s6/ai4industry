"""Optional local dependency; mandatory in Docker QA stage."""
import unittest,importlib.util
from fractions import Fraction as F
from fullbook.compiler.runtime import warmup,probe
from fullbook.compiler.units import parse
if importlib.util.find_spec('hypothesis'):
 from hypothesis import given,settings,strategies as st
 class Properties(unittest.TestCase):
  @classmethod
  def setUpClass(cls):warmup()
  @settings(max_examples=160,deadline=None,derandomize=True)
  @given(st.integers(1,500),st.integers(0,100),st.sampled_from([100,200,400,500,800,1000]),st.permutations((0,1,2,3)))
  def test_frame_mutation(self,p,o,r,permutation):
   # Rates chosen to guarantee integer microseconds for a whole byte.
   expected=(p+o)*8000//r;values=[expected,expected+1,expected+2,expected+3]
   q={'question':f'không có khoảng nghỉ; dữ liệu {8*p} bit; phụ trợ {o} byte; tốc độ bit {r} kbit/s. Tính thời gian phát khung?', 'question_type':'single_choice','options':{chr(65+i):f'{values[j]} μs' for i,j in enumerate(permutation)}}
   a=probe(q);self.assertEqual(a['matching']['answer'],chr(65+permutation.index(0)))
  @settings(max_examples=100,deadline=None,derandomize=True)
  @given(st.integers(0,100000))
  def test_exact_unit(self,n):self.assertEqual(parse(f'{n} byte','information')[0],parse(f'{n*8} bit','information')[0])
else:
 @unittest.skip('hypothesis unavailable locally')
 class Properties(unittest.TestCase):
  def test_missing(self):pass
if __name__=='__main__':unittest.main(verbosity=2)
