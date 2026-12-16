"""Source-led DEV2.1.3 CPU proof tests. No GPU claims or holdout."""
import unittest, os, json, random, contextlib, io
from unittest.mock import patch
from pathlib import Path
from fullbook.compiler import text_parity_proof as pp,text_reasoning as tr
from fullbook.bridge import blocks
from sample_parser import split_sample,_scope
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
CASE=next(c for c in json.loads((Path(__file__).parent/'v226_dev2_text_cases.json').read_text()) if c['id']=='dev2-text-12')
ITEM=split_sample(CASE['raw']); Q={'question':ITEM[1],'question_type':ITEM[0][1],'options':ITEM[2]}
class Proof(unittest.TestCase):
 @classmethod
 def setUpClass(cls):tr.warmup()
 def test_replay(self):
  p=pp.prove(Q,B);self.assertEqual(p['answer'],'A,B,D');self.assertEqual([v['truth'] for v in p['checks'].values()],[True,True,False,True]);self.assertEqual(p['checks']['B']['syndrome'],1);self.assertEqual(pp.prove({**Q,'question':'ma '+Q['question'].rstrip('?')},B)['answer'],'A,B,D')
 def test_mutations(self):
  rng=random.Random(20261214)
  for _ in range(300):
   ns=rng.sample(range(1,200),6);odd=sum(n%2 for n in ns)
   if not 2<=odd<=5:continue
   opts={k:f'{n} bit bị đảo chắc chắn được phát hiện' for k,n in zip('ABCDEF',ns)}
   expected=','.join(k for k,n in zip('ABCDEF',ns) if n%2)
   p=pp.prove({**Q,'options':opts},B);self.assertEqual(p['answer'],expected)
 def test_permutation(self):
  rng=random.Random(12);v=list(Q['options'].values())
  for _ in range(24):
   rng.shuffle(v);opts=dict(zip('ABCD',v));p=pp.prove({**Q,'options':opts},B);self.assertEqual(p['answer'],','.join(k for k,s in opts.items() if s!=ITEM[2]['C']))
 def test_negative_question(self):
  p=pp.prove({**Q,'question':Q['question'].replace('nào đúng','nào sai'),'question_type':'single_choice'},B);self.assertEqual(p['answer'],'C')
 def test_unknown_scope(self):
  for s in (Q['question'].replace('một chiều','hai chiều'),Q['question'].replace('một chiều','một chiều kết hợp CRC'),Q['question']+' Giả sử còn dùng CRC.',Q['question'].replace('các bit bị đảo','tối đa ba bit lỗi')):self.assertIsNone(pp.prove({**Q,'question':s},B))
 def test_unknown_option(self):
  for s in ('Tối đa ba bit lỗi chắc chắn được phát hiện','Ba bit lỗi chắc chắn được phát hiện nếu dùng CRC','Ba bit lỗi không chắc chắn được phát hiện','Không có lỗi','0 bit bị đảo được phát hiện','Có thể sửa được ba bit lỗi'):
   self.assertIsNone(pp.prove({**Q,'options':{**Q['options'],'B':s}},B),s)
 def test_missing_source(self):
  self.assertIsNone(pp.prove(Q,{**B,'matched_blocks':frozenset()}));self.assertIsNone(pp.prove(Q,None));self.assertIsNone(pp.prove(Q,B,budget_ms=-1))
 def test_negated_exact_and_class(self):
  self.assertTrue(pp.proposition('4 bit lỗi chắc chắn không được phát hiện')['truth']);self.assertFalse(pp.proposition('5 bit bị đảo chắc chắn không được phát hiện')['truth']);self.assertTrue(pp.proposition('Số bit lỗi lẻ được phát hiện')['truth']);self.assertFalse(pp.proposition('Có thể có lỗi số bit lẻ không bị phát hiện')['truth'])
 def test_shape(self):
  self.assertIsNone(pp.prove({**Q,'question_type':'single_choice'},B));self.assertIsNone(pp.prove({**Q,'description':'hình'},B));self.assertIsNone(pp.prove({**Q,'options':{'A':'Một bit lỗi chắc chắn được phát hiện','C':'Ba bit lỗi chắc chắn được phát hiện'}},B))
 def test_native_gating(self):
  with patch.dict(os.environ,{'AI4I_V226_TEXT_PROOF':'guard'}):
   self.assertEqual(pp.native_candidate(Q,B)['status'],'unsupported');t=_scope.set(ITEM)
   try:
    with contextlib.redirect_stdout(io.StringIO()):r=pp.native_candidate(Q,B)
    self.assertEqual(r['answer'],'A,B,D');self.assertEqual(r['rule'],'v226_text_proof_parity')
    with patch.dict(os.environ,{'AI4I_V226_TEXT_PROOF':'off'}):self.assertEqual(pp.native_candidate(Q,B)['status'],'unsupported')
   finally:_scope.reset(t)
 def test_advisory(self):
  packet,proof=pp.advisory(Q,B);self.assertIn('3 mod 2 = 1',packet);self.assertIn('b00441',packet);self.assertLessEqual(len(packet),900)
  def original(q,context,cond):return context
  ns={'prompt_for':original};exec('def inputs(q,context,cond): return prompt_for(q,context,cond)',ns)
  with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'assist','AI4I_V226_TEXT_PROOF':'advisory','AI4I_V226_TEXT_RANK':'contrastive'}):
   self.assertTrue(tr.install_prompt_adapter(ns['inputs']))
   with tr.request_context(B),contextlib.redirect_stdout(io.StringIO()) as log:
    self.assertIn('3 mod 2 = 1',ns['inputs'](Q,'base','OWC'));self.assertIn('V226_TEXT_PROOF_ADVISORY',log.getvalue())
    self.assertNotIn('3 mod 2 = 1',ns['inputs'](Q,'base','R1'))
if __name__=='__main__':unittest.main(verbosity=2)
