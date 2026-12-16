import json,os,unittest,sys
from pathlib import Path
from unittest.mock import patch
from fullbook.compiler.expert_evidence import retrieve,scope_for,reader_hints,with_reader_hint,contextual_claim
from fullbook.compiler.plan_selection import plans_for,experiment,selection_prompt
from fullbook.compiler.planner import validate
from fullbook.compiler.all_experts import patch_sem_constructor,local_backbone_config
from fullbook.compiler.neural_verifier import experiment as nli
from sample_parser import split_sample

class Repair(unittest.TestCase):
 def test_section_and_all_options(self):
  stem='Những nhận định nào SAI về RS-422?'
  self.assertEqual(scope_for(stem)[1],'RS-422')
  for c in ('Dùng điện áp chênh lệch đối xứng','Điện áp chênh lệch dương tương ứng logic 1','Có thể truyền đến 1200 m không cần bộ lặp','Điện áp chênh lệch ở đầu thu tối thiểu 200 V'):
   r=retrieve('A',c,stem,'',{},{});self.assertEqual(r[0][0],'b00575');self.assertNotIn('b00577',[k for k,_ in r]);self.assertIn('RS-422',contextual_claim(stem,c,'multi_answer'))
 def test_scope_not_cross(self):
  stem='Các nhận định nào đúng về RS-232?';r=retrieve('A','Điện áp chênh lệch dương tương ứng logic 1',stem,'',{},{});self.assertNotIn('b00575',[k for k,_ in r])
 def test_reader_extracts_full_sentence(self):
  raw='Câu 1. (Chọn 1 đáp án)\nGiao thức nào sử dụng CRC?\nA. CAN\nB. ABC';_,stem,opts=split_sample(raw)
  ctx={'nli_input':({'question':stem,'question_type':'single_choice','options':opts},'',{}),'binding':{}}
  text='Không sử dụng CRC trong chế độ này. CAN sử dụng CRC khi truyền.'
  class Fake:
   def score(self,q,c):return [{'span':'CAN','start':text.index('CAN'),'end':text.index('CAN')+3,'null_margin':3}]
  with patch('fullbook.compiler.expert_evidence.retrieve',return_value=[('s1',text)]):
   r=reader_hints(raw,ctx,Fake());self.assertEqual(r['status'],'scored',r);self.assertIsNone(r['candidate']);self.assertIn('CAN sử dụng CRC khi truyền.',r['hints']['lookup'][0]['text'])
 def test_fused_never_replaces_primary_or_invents(self):
  a='Đoạn gốc thứ nhất đủ điều kiện kiểm tra.';b='Đoạn gốc thứ hai đủ điều kiện kiểm tra. Câu tiếp theo.';h=b[:b.index(' Câu')]
  hits=[('a',a),('b',b)];hints={'A':[{'source':'a','start':0,'end':len(a),'text':a},{'source':'b','start':0,'end':len(h),'text':h}]}
  self.assertEqual(with_reader_hint('A',hits,hints),[('a',a),('b',h)])
  hints['A'][1]['text']='bịa';self.assertEqual(with_reader_hint('A',hits,hints),hits)
 def test_sem_patch_exact(self):
  s='self.bert = AutoModel.from_pretrained(config.model_name)';self.assertIn('AutoModel.from_config(_local_backbone_config(config.model_name))',patch_sem_constructor(s));self.assertNotIn('from_pretrained',patch_sem_constructor(s))
  for bad in ('',s+'\n'+s):
   with self.assertRaises(ValueError):patch_sem_constructor(bad)
 def test_sem_bad_manifest(self):
  import tempfile
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'manifest.json').write_text(json.dumps({'repo':'bad','revision':'x','sha256':'x'}));(p/'config.json').write_text('{}')
   # In real runtime transformers exists; mock import here for local CPU-only tests.
   import types
   with patch.dict(sys.modules,{'transformers':types.SimpleNamespace(AutoConfig=None)}):
    with self.assertRaises(ValueError):local_backbone_config(p,'microsoft/infoxlm-large')
 def test_four_prior_diagnostics(self):
  from fullbook.compiler.planner import shortlist
  rows=json.loads((Path(__file__).parent/'v226_dev256_cases.json').read_text())[-4:]
  for c in rows:
   _,stem,opts=split_sample(c['raw']);ids=shortlist(stem);plans=plans_for(stem,ids);self.assertTrue(plans,c['id']);rr=[validate(stem,p,ids,opts) for p in plans];self.assertEqual([r['matching']['answer'] for r in rr if r.get('matching',{}).get('status')=='candidate'],[c['answer']],c['id'])
 def test_planner_unbound_rejected(self):
  stem='Tốc độ bit 500 kbit/s, tốc độ bit 800 kbit/s. Tính thời gian bit?';plans=plans_for(stem,['bit_time']);self.assertTrue(plans);self.assertTrue(all(validate(stem,p,['bit_time'],{'A':'2 μs','B':'1,25 μs'})['status']=='abstain' for p in plans))
 def test_planner_shadow_cpu_unique(self):
  raw='Câu 1. (Chọn 1 đáp án)\nKỹ sư ghi tốc độ bit 500 kbit/s. Tính thời gian bit?\nA. 2 μs\nB. 4 μs'
  with patch.dict(os.environ,{'AI4I_V226_COMPACT':'select'}),patch('fullbook.compiler.runtime.probe',return_value={'status':'abstain'}):
   r=experiment(raw,{'valid':True,'method':'primary'},None,select=lambda *_:self.fail('no extra inference for unique plan'));self.assertEqual(r['candidate'],'A',r);self.assertEqual(r['extra_inference'],0);self.assertFalse(r['automatic_answer_allowed'])
 def test_planner_id_selection_and_conflict(self):
  raw='Câu 1. (Chọn 1 đáp án)\nKỹ sư ghi tốc độ bit 500 kbit/s. Tính thời gian bit?\nA. 2 μs\nB. 4 μs';_,stem,opts=split_sample(raw);p=plans_for(stem,['bit_time'])[0]
  def report(x):return {'status':'advisory','matching':{'status':'candidate','answer':x}}
  with patch.dict(os.environ,{'AI4I_V226_COMPACT':'select'}),patch('fullbook.compiler.runtime.probe',return_value={'status':'abstain'}),patch('fullbook.compiler.plan_selection.plans_for',return_value=[p,p]):
   for outcomes,score,expected in [(['A','A'],{'1':.8,'2':.1,'Z':.1},'A'),(['A','B'],{'1':.8,'2':.1,'Z':.1},None),(['A','A'],{'1':.1,'2':.1,'Z':.8},None)]:
    with patch('fullbook.compiler.plan_selection.validate',side_effect=list(map(report,outcomes))):
     r=experiment(raw,{'valid':True,'method':'primary'},None,select=lambda prompt,labels:score);self.assertEqual(r['candidate'],expected);self.assertEqual(r['extra_inference'],1)
  self.assertNotIn('4 μs',selection_prompt(stem,[p]))
 def test_nli_overlength_neutral_handling(self):
  raw='Câu 1. (Đúng/sai)\nMột byte gồm tám bit.\nA. Đúng\nB. Sai';_,stem,opts=split_sample(raw);ctx={'binding':{},'expert_retrieval':'section_v2','nli_input':({'question':stem,'question_type':'true_false','options':opts},'',{})}
  class Fake:
   device='mock'
   def score(self,p):return [None,{'entailment':.95,'neutral':.025,'contradiction':.025}]
  with patch.dict(os.environ,{'AI4I_V226_NLI':'shadow'}),patch('fullbook.compiler.expert_evidence.retrieve',return_value=[('x','Một đoạn rất dài'),('y','Một byte gồm tám bit.')]):
   r=nli(raw,{'valid':True,'method':'primary'},ctx,Fake());self.assertTrue(r['candidate'],r);self.assertEqual(r['skipped_overlength'],1);self.assertFalse(r['automatic_answer_allowed'])
if __name__=='__main__':unittest.main(verbosity=2)
