import json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
from fullbook.compiler.neural_verifier import claims,decide,evidence_for,capture,experiment as nli
from fullbook.compiler.compact_planner import parse_proposals,evaluate_proposals,experiment as planner,plan_prompt
from sample_parser import split_sample
class Dev256(unittest.TestCase):
 def test_nli_states(self):
  e={'entailment':.9,'neutral':.05,'contradiction':.05};c={'entailment':.05,'neutral':.05,'contradiction':.9};u={'entailment':.1,'neutral':.8,'contradiction':.1}
  self.assertEqual([decide(x) for x in ([e],[c],[u],[e,c],[],[{'entailment':1}],[{'entailment':float('nan'),'neutral':0,'contradiction':0}])],['TRUE','FALSE','UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN'])
 def test_claim_shape(self):
  opts={'A':'CAN có cơ chế CRC','B':'CAN sử dụng bit kiểm tra'}
  self.assertEqual(claims('Những nhận định nào đúng về CAN?',opts,'multi_answer'),(opts,False))
  self.assertEqual(claims('Những phát biểu nào sai về CAN?',opts,'multi_answer'),(opts,True))
  self.assertIsNone(claims('Ngoại trừ nhận định nào đúng?',opts,'multi_answer'))
  self.assertIsNone(claims('Các cơ chế nào?',opts,'multi_answer'))
  self.assertEqual(claims('Một byte gồm tám bit.',{'A':'Sai','B':'Đúng'},'true_false'),({'statement':'Một byte gồm tám bit.'},False))
 def test_bound_source(self):
  r={'checks':{'A':{'evidence_ids':['r']}},'evidence':[{'id':'r','binding':'runtime_block_match','source':{'block_ids':['b1']}}]}
  with patch('fullbook.compiler.neural_verifier.blocks',return_value={'b1':{'text':'CAN sử dụng mã căn cước để biểu diễn nội dung của thông báo.'}}):
   self.assertEqual(evidence_for('A','CAN dùng mã căn cước','CAN','',r,{'matched_blocks':{'b1'}})[0][0],'b1')
   self.assertFalse(evidence_for('A','CAN dùng mã căn cước','CAN','',r,{'matched_blocks':set()}))
   r['evidence'][0]['blocked']=True
   self.assertFalse(evidence_for('A','CAN dùng mã căn cước','CAN','',r,{'matched_blocks':{'b1'}}))
 def test_capture_modes(self):
  q={'question':'Một byte gồm tám bit.','question_type':'true_false','options':{'A':'Đúng','B':'Sai'}};ctx={}
  with patch.dict(os.environ,{'AI4I_V226_NLI':'off'}):capture(q,'context','R1',ctx,{});self.assertFalse(ctx)
  with patch.dict(os.environ,{'AI4I_V226_NLI':'shadow'}):
   capture(q,'context','R1',ctx,{});capture(q,'context2','R1',ctx,{});self.assertTrue(ctx['nli_conflict'])
 def test_nli_no_override(self):
  raw='Câu 1. (Đúng/sai)\nMột byte gồm tám bit.\nA. Đúng\nB. Sai';_,stem,opts=split_sample(raw)
  q={'question':stem,'question_type':'true_false','options':opts};base={'valid':True,'method':'primary','answer':'S','canonical_answer':False};ctx={'binding':{},'nli_input':(q,'Một byte gồm tám bit, mỗi bit biểu diễn một trạng thái nhị phân.',{})}
  class V:
   device='mock'
   def score(self,p):return [{'entailment':.9,'neutral':.05,'contradiction':.05} for _ in p]
  with patch.dict(os.environ,{'AI4I_V226_NLI':'shadow'}):
   r=nli(raw,base,ctx,V());self.assertTrue(r['candidate'],r);self.assertFalse(r['automatic_answer_allowed']);self.assertFalse(base['canonical_answer']);self.assertIsNone(nli(raw,{**base,'method':'calculation'},ctx,V()))
 def test_strict_plans(self):
  p={'formula_id':'bit_time','target_quote':'Tính thời gian bit?','slots':[{'role':'rate','quote':'tốc độ bit 500 kbit/s','quantity':'500 kbit/s'}]}
  self.assertEqual(len(parse_proposals(json.dumps([p,p]))),2)
  for s in ('[]','{}','[{},{}]','[{"formula_id":"x","formula_id":"y"}]',json.dumps([p]*4),'```json\n[]\n```'):
   with self.assertRaises(ValueError):parse_proposals(s)
 def test_plan_agreement_and_conflict(self):
  def report(x):return {'status':'advisory','matching':{'status':'candidate','answer':x}}
  with patch('fullbook.compiler.compact_planner.validate',side_effect=[report('A'),report('A')]):
   r=evaluate_proposals('',{},[],[1,2]);self.assertEqual(r['candidate'],'A');self.assertFalse(r['automatic_answer_allowed'])
  with patch('fullbook.compiler.compact_planner.validate',side_effect=[report('A'),report('B')]):self.assertIsNone(evaluate_proposals('',{},[],[1,2])['candidate'])
 def test_real_symbolic_execution(self):
  stem='Khung đang xét gồm 43 byte dữ liệu và 17 byte phụ trợ, trên bus tốc độ bit 400 kbit/s, không có khoảng nghỉ. Hãy cho biết thời gian phát khung?'
  p={'formula_id':'frame_time','target_quote':'Hãy cho biết thời gian phát khung?','slots':[{'role':'payload','quote':'43 byte dữ liệu','quantity':'43 byte'},{'role':'overhead','quote':'17 byte phụ trợ','quantity':'17 byte'},{'role':'rate','quote':'tốc độ bit 400 kbit/s','quantity':'400 kbit/s'}]}
  opts=dict(A='1202 μs',B='1200 μs',C='1203 μs',D='1201 μs')
  r=evaluate_proposals(stem,opts,['frame_time'],parse_proposals(json.dumps([p])));self.assertEqual(r['candidate'],'B',r);self.assertFalse(r['automatic_answer_allowed'])
  p['slots'][0]['quantity']='44 byte'
  r=evaluate_proposals(stem,opts,['frame_time'],parse_proposals(json.dumps([p])));self.assertIsNone(r['candidate'],r)
 def test_planner_guard_skip(self):
  with patch.dict(os.environ,{'AI4I_V226_COMPACT':'shadow'}):self.assertIsNone(planner('raw',{'valid':True,'method':'calculation'},{}))
 def test_planner_one_call(self):
  raw='Câu 1. (Chọn 1 đáp án)\nKỹ sư ghi tốc độ bit 500 kbit/s. Tính thời gian bit?\nA. 2 μs\nB. 4 μs';calls=[]
  def gen(p):calls.append(p);return '[{"formula_id":"unknown","target_quote":"?","slots":[]}]'
  with patch.dict(os.environ,{'AI4I_V226_COMPACT':'shadow'}),patch('fullbook.compiler.runtime.probe',return_value={'status':'abstain'}),patch('fullbook.compiler.compact_planner.shortlist',return_value=['bit_time']):
   r=planner(raw,{'valid':True,'method':'primary'},None,generate=gen);self.assertEqual(len(calls),1);self.assertEqual(r['extra_inference'],1);self.assertIsNone(r['candidate']);self.assertNotIn('4 μs',calls[0])
if __name__=='__main__':unittest.main(verbosity=2)
