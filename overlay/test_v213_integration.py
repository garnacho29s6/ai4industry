import unittest,time
from ai4industry import engine
from ai4industry.policy import output_cap
from ai4industry.prompt import prompt_for
import v213_overlay as o
calls=[];responses=[]
def inputs(self,q,evidence,cond):return prompt_for(q,'context',cond)
def gen(self,q,evidence,cond,deadline):
 cap=output_cap(cond,q);calls.append((cond,cap,self._model_inputs(q,evidence,cond)));raw,hit=responses.pop(0)
 return dict(raw=raw,condition=cond,input_tokens=100,output_tokens=5,visual_tokens=0,preprocess_seconds=.01,generation_seconds=.1,hit_max_new_tokens=hit)
engine.AI4Industry._generate=gen;engine.AI4Industry._model_inputs=inputs;o.install('v213_speed')
def q(s,kind='single_choice',opts=('a','b','c','d')):return dict(question=s,question_type=kind,options=dict(zip('ABCD',opts)),description=None)
class Tests(unittest.TestCase):
 def invoke(self,q,replies,cond='R1',evidence=None):
  calls.clear();responses[:]=replies;ai=object.__new__(engine.AI4Industry);r=ai._generate(q,evidence or {},cond,time.perf_counter()+60);self.assertFalse(responses);self.assertNotIn('_model_inputs',ai.__dict__);return r
 def test_direct_old_cap(self):
  r=self.invoke(q('TCP thuộc tầng nào?'),[('FINAL: B',True)]);self.assertEqual(calls[0][:2],('R3',24));self.assertIsNone(r['v213']['retry'])
 def test_direct_tf(self):
  r=self.invoke(q('Ethernet dùng cơ chế truy nhập phân tán.','true_false',('Đúng','Sai')),[('FINAL: True',False)]);self.assertEqual(calls[0][:2],('R3',32));self.assertTrue(r['v213']['direct'])
 def test_invalid_retry(self):
  r=self.invoke(q('TCP thuộc tầng nào?'),[('invalid',True),('Lý do.\nFINAL: B',False)]);self.assertEqual([x[:2] for x in calls],[('R3',24),('R1',256)]);self.assertEqual(r['output_tokens'],10)
 def test_short_full_cap(self):
  r=self.invoke(q('Tại sao dùng TCP?'),[('Lý do.\nFINAL: B',True)]);self.assertIn('tối đa 6 từ',calls[0][2]);self.assertEqual(calls[0][:2],('R1',256));self.assertTrue(r['v213']['short']);self.assertIsNone(r['v213']['retry'])
 def test_short_retry_restore(self):
  self.invoke(q('Tại sao dùng TCP?'),[('invalid',True),('Lý do.\nFINAL: B',False)]);self.assertIn('tối đa 6 từ',calls[0][2]);self.assertIn('20 từ',calls[1][2])
 def test_visual_original(self):
  r=self.invoke(q('TCP thuộc tầng nào?'),[('Lý do.\nFINAL: B',True)],evidence={'images':[1]});self.assertIn('20 từ',calls[0][2]);self.assertFalse(r['v213']['direct']);self.assertFalse(r['v213']['short'])
 def test_calc_original(self):
  r=self.invoke(q('TCP thuộc tầng nào?'),[('Lý do.\nFINAL: B',False)],cond='CALC');self.assertEqual(calls[0][:2],('CALC',384));self.assertFalse(r['v213']['short'])
if __name__=='__main__':unittest.main(verbosity=2)
