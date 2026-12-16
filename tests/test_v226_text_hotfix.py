"""DEV2.1.1 retrieval regression; CPU only, no automatic answer authorization."""
import unittest,os,json,random,contextlib,io
from pathlib import Path
from unittest.mock import patch
from fullbook.compiler import text_reasoning as tr,text_semantic as sem
from fullbook.bridge import blocks
from sample_parser import split_sample
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset(tr.records('diagram_assets'))}
MISSING={**B,'matched_blocks':B['matched_blocks']-{'b00441'}}
CASE=next(c for c in json.loads((Path(__file__).parent/'v226_dev2_text_cases.json').read_text()) if c['id']=='dev2-text-12')
_,stem,opts=split_sample(CASE['raw'])
Q={'question':stem,'options':opts,'question_type':'multi_answer'}
class Hotfix(unittest.TestCase):
 @classmethod
 def setUpClass(cls):tr.warmup()
 def probe(self,q=Q,binding=B):
  with patch.dict(os.environ,{'AI4I_V226_TEXT_RANK':'contrastive'}):return tr.probe(q,binding,budget_ms=200)
 def test_known_failure(self):
  p=self.probe();self.assertEqual(p['status'],'evidence');self.assertTrue(all('edge_rule_009' in c['evidence_ids'] for c in p['checks'].values()));self.assertIsNone(p['candidate']);self.assertFalse(p['automatic_answer_allowed']);self.assertEqual(p['extra_inference'],0)
  packet=tr.context_packet(p,'');self.assertLessEqual(len(packet),900);self.assertIn('một hoặc ba bit',packet);self.assertIn('hai bit',packet);self.assertIn('HD−1=1',packet);self.assertIn('b00441',packet)
 def test_bound_source_required(self):
  p=self.probe(binding=MISSING);self.assertNotIn('edge_rule_009',[r['id'] for r in p['evidence']]);self.assertNotIn('b00441',tr.context_packet(p,''))
 def test_aliases(self):
  for phrase in ('bit chẵn lẻ một chiều','parity bit một chiều','parity đơn','single parity','one-dimensional parity','Parity một chiều'):
   p=self.probe({**Q,'question':f'Xét {phrase}, với số bit bị đảo trong bức điện.'});self.assertIn('edge_rule_009',[r['id'] for r in p['evidence']],phrase)
 def test_no_scope_expansion(self):
  for phrase in ('bit chẵn lẻ hai chiều','parity ma trận','bit chẵn lẻ','parity hai chiều','bit chẵn lẻ một chiềux'):
   self.assertNotIn('Parity một chiều',sem._mentions(phrase,tr.index()[2]))
   p=self.probe({**Q,'question':f'Xét {phrase}, nhận định nào đúng?'});self.assertNotIn('edge_rule_009',[r['id'] for r in p.get('evidence',[])],phrase)
 def test_permutations(self):
  packet=tr.context_packet(self.probe(),'');rng=random.Random(21);v=list(opts.values())
  for _ in range(12):
   rng.shuffle(v);self.assertEqual(tr.context_packet(self.probe({**Q,'options':dict(zip('ABCD',v))}),''),packet)
 def test_new_counts_no_label_dependency(self):
  for n in (4,5,6,7,8,9):
   p=self.probe({'question':'Trong parity một chiều, xét chính xác số bit đảo.', 'options':{'A':f'{n} bit lỗi được phát hiện','B':'Không phát hiện lỗi'},'question_type':'single_choice'});self.assertIn('edge_rule_009',[r['id'] for r in p['evidence']]);self.assertIsNone(p['candidate'])
 def test_visual_and_explicit_table_unchanged(self):
  for s in ('Quan sát hình 2.18 về bit chẵn lẻ một chiều','Theo bảng 999.9 về bit chẵn lẻ một chiều'):
   self.assertEqual(self.probe({**Q,'question':s})['status'],'abstain')
 def test_legacy_and_off(self):
  with patch.dict(os.environ,{'AI4I_V226_TEXT_RANK':'legacy'}):self.assertEqual(tr.probe(Q,B,budget_ms=200)['status'],'abstain')
  calls=[]
  def original(q,context,cond):calls.append(context);return context
  ns={'prompt_for':original};exec('def inputs(q,context,cond): return prompt_for(q,context,cond)',ns)
  with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'assist','AI4I_V226_TEXT_RANK':'contrastive'}):
   self.assertTrue(tr.install_prompt_adapter(ns['inputs']))
   with tr.request_context(B),contextlib.redirect_stdout(io.StringIO()) as log:
    p=ns['inputs'](Q,'baseline','OWC');self.assertIn('b00441',p);self.assertIn('packet_source_blocks',log.getvalue());self.assertEqual(ns['inputs'](Q,'baseline','OWC'),p)
   self.assertEqual(ns['inputs'](Q,'baseline','OWC'),'baseline')
  with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'off'}),tr.request_context(B):self.assertEqual(ns['inputs'](Q,'baseline','OWC'),'baseline')
 def test_budget(self):
  p=self.probe();self.assertEqual(tr.context_packet(p,'',limit_chars=300),'');self.assertEqual(tr.context_packet(p,'edge_rule_009'),'')
if __name__=='__main__':unittest.main(verbosity=2)
