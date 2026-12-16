import sys,time,os,unittest
sys.path.insert(0,os.getcwd())
from ai4industry import engine
from ai4industry.policy import output_cap
import v210_overlay as o
calls=[]
responses=[]
def fake(self,q,evidence,cond,deadline):
 cap=output_cap(cond,q);calls.append((cond,cap));raw=responses.pop(0)
 return {'condition':cond,'raw':raw,'input_tokens':100,'output_tokens':4,'visual_tokens':0,'hit_max_new_tokens':False,'preprocess_seconds':.01,'generation_seconds':.1}
engine.AI4Industry._generate=fake
o.install('v210_balanced')
class Hooks(unittest.TestCase):
 def test_direct_then_baseline_retry(self):
  calls.clear();responses[:]=['not an answer','Lý do.\nFINAL: B']
  q={'question':'TCP viết tắt của gì?','description':'','question_type':'single_choice','options':{'A':'a','B':'b','C':'c','D':'d'}}
  r=engine.AI4Industry._generate(object(),q,{'image':None},'R1',time.perf_counter()+60)
  self.assertEqual(calls,[('R3',min(24,output_cap('R3',q))),('R1',output_cap('R1',q))])
  self.assertEqual(r['raw'],'Lý do.\nFINAL: B');self.assertEqual(r['output_tokens'],8);self.assertEqual(r['input_tokens'],200);self.assertEqual(len(r['v210_attempts']),2)
 def test_direct_valid(self):
  calls.clear();responses[:]=['FINAL: B']
  q={'question':'TCP viết tắt của gì?','description':'','question_type':'single_choice','options':{'A':'a','B':'b','C':'c','D':'d'}}
  r=engine.AI4Industry._generate(object(),q,{'image':None},'R1',time.perf_counter()+60)
  self.assertEqual(calls,[('R3',min(24,output_cap('R3',q)))]);self.assertEqual(r['condition'],'R1');self.assertTrue(r['v210']['direct'])
 def test_conflict_retries(self):
  calls.clear();responses[:]=['Sai. Lý do.\nFINAL: True','FINAL: False']
  q={'question':'Mệnh đề?','description':'','question_type':'true_false','options':{'A':'Đúng','B':'Sai'}}
  r=engine.AI4Industry._generate(object(),q,{'image':None},'R1',time.perf_counter()+60)
  self.assertEqual(calls,[('R1',min(64,output_cap('R1',q))),('R3',output_cap('R3',q))]);self.assertEqual(r['raw'],'FINAL: False');self.assertEqual(r['v210']['retry'],'explicit_label_conflict')
 def test_vision_no_direct(self):
  calls.clear();responses[:]=['FINAL: A']
  q={'question':'TCP viết tắt của gì?','description':'','question_type':'single_choice','options':{'A':'a','B':'b','C':'c','D':'d'}}
  r=engine.AI4Industry._generate(object(),q,{'image':{'asset_id':'x'}},'R1',time.perf_counter()+60)
  self.assertEqual(calls,[('R1',min(64,output_cap('R1',q)))]);self.assertFalse(r['v210']['direct'])
if __name__=='__main__':unittest.main(verbosity=2)
