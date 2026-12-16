import json,os,unittest,sys
from unittest.mock import patch
from fullbook.compiler.all_experts import capture,export,sem_prob,exact_match,best_span,read_candidate
from fullbook.compiler.neural_verifier import decide
from sample_parser import split_sample
class AllExperts(unittest.TestCase):
 def test_capture_off(self):
  ctx={};q={'question_type':'single_choice','options':{'A':'a','B':'b'}}
  with patch.dict(os.environ,{'AI4I_V226_EXPERTS':'off'}):capture(q,'context',ctx,{})
  self.assertFalse(ctx)
 def test_capture_and_export(self):
  q={'question_type':'single_choice','options':{'A':'a','B':'b'}};ctx={'binding':{'matched_blocks':{'b2','b1'}}};base={'valid':True}
  with patch.dict(os.environ,{'AI4I_V226_EXPERTS':'capture'}):
   capture(q,'context',ctx,{});r=export(base,ctx);self.assertEqual(r['binding']['matched_blocks'],['b1','b2']);self.assertEqual(r['nli_input'][1],'context');json.dumps(r)
   self.assertIsNone(export({**base,'method':'calculation'},ctx));self.assertIsNone(export({**base,'image_assets':['x']},ctx));self.assertIsNone(export({'valid':False},ctx))
   capture(q,'other',ctx,{});self.assertIsNone(export(base,ctx))
 def test_capture_identical(self):
  q={'question_type':'multi_answer','options':{'A':'x','B':'y'}};ctx={'binding':{}}
  with patch.dict(os.environ,{'AI4I_V226_EXPERTS':'capture'}):
   capture(q,'same',ctx,{});capture(q,'same',ctx,{});self.assertIsNotNone(export({'valid':True},ctx))
 def test_labels(self):
  self.assertEqual(decide([sem_prob([.05,.9,.05])]),'TRUE');self.assertEqual(decide([sem_prob([.05,.05,.9])]),'FALSE');self.assertEqual(decide([sem_prob([.9,.05,.05])]),'UNKNOWN');self.assertEqual(decide([sem_prob([.05,.05,.9]),sem_prob([.05,.9,.05])]),'UNKNOWN')
  with self.assertRaises(ValueError):sem_prob([.5,.5])
 def test_exact(self):
  self.assertEqual(exact_match('  Mạng CAN. ',{'A':'Mạng CAN','B':'CAN'}),'A');self.assertIsNone(exact_match('CAN',{'A':'Mạng CAN','B':'CAN protocol'}));self.assertIsNone(exact_match('CAN',{'A':'CAN','B':'can'}))
 def test_span(self):
  # high scores on question/padding must be ignored
  self.assertEqual(best_span([0,99,4,1,99],[0,99,1,5,99],[(0,0),(0,1),(0,3),(4,7),(0,0)],[None,0,1,1,None],'CAN bus')['span'],'CAN bus')
  self.assertIsNone(best_span([0],[0],[(0,0)],[None],'CAN'))
 def test_span_nonfinite(self):
  with self.assertRaises(ValueError):best_span([float('nan')],[0],[(0,0)],[None],'CAN')
 def test_span_null_margin(self):
  self.assertLess(best_span([8,3],[8,3],[(0,0),(0,3)],[None,1],'CAN')['null_margin'],0)
 def test_reader_context(self):
  raw='Câu 1. (Chọn 1 đáp án)\nGiao thức nào sử dụng CRC?\nA. CAN\nB. ABC';_,stem,opts=split_sample(raw)
  ctx={'nli_input':({'question':stem,'question_type':'single_choice','options':opts},'CAN sử dụng CRC trong quá trình truyền dữ liệu.',{}),'binding':{}}
  class Fake:
   def score(self,q,c):return [{'span':'CAN','null_margin':5,'start':0,'end':3,'score':10} for _ in c]
  with patch('fullbook.compiler.neural_verifier.evidence_for',return_value=[('source','CAN sử dụng CRC trong quá trình truyền dữ liệu.')]),patch('fullbook.compiler.choice_funnel.validate_candidate',return_value=('A','A')):
   r=read_candidate(raw,ctx,Fake());self.assertEqual(r['candidate'],'A',r);self.assertFalse(r['automatic_answer_allowed'])
   ctx['nli_input'][0]['options']={'A':'wrong','B':'ABC'};self.assertIsNone(read_candidate(raw,ctx,Fake())['candidate'])
 def test_reader_conflict(self):
  raw='Câu 1. (Chọn 1 đáp án)\nGiao thức nào sử dụng CRC?\nA. CAN\nB. ABC';_,stem,opts=split_sample(raw)
  ctx={'nli_input':({'question':stem,'question_type':'single_choice','options':opts},'',{}),'binding':{}}
  class Fake:
   def score(self,q,c):return [{'span':s,'null_margin':5,'start':0,'end':3,'score':10} for s in ['CAN','ABC']]
  with patch('fullbook.compiler.neural_verifier.evidence_for',return_value=[('s1','CAN'),('s2','ABC')]):self.assertIsNone(read_candidate(raw,ctx,Fake())['candidate'])
if __name__=='__main__':unittest.main(verbosity=2)
