import unittest,random,json,os,io,contextlib
from unittest.mock import patch
from pathlib import Path
from fullbook.compiler import text_claims as c,text_reasoning as tr
from fullbook.bridge import blocks
from sample_parser import split_sample,_scope
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
EMPTY={**B,'matched_blocks':frozenset()}
CASES=json.loads((Path(__file__).parent/'v226_claim_cases.json').read_text())
def question(raw):
    item=split_sample(raw);return {'question':item[1],'question_type':item[0][1],'options':item[2]}
def answer(case):return ','.join(case['answer']) if isinstance(case['answer'],list) else case['answer']
class Claims(unittest.TestCase):
 @classmethod
 def setUpClass(cls):tr.warmup();c.index()
 def test_source_cases(self):
    for a in CASES:
      with self.subTest(case=a['id']):self.assertEqual(c.prove(question(a['raw']),B)['answer'],answer(a))
 def test_permutations(self):
    rng=random.Random(2204);n=0
    for a in CASES:
      q=question(a['raw']);true={q['options'][k] for k in answer(a).split(',')};opts=list(q['options'].values())
      for _ in range(12):
        rng.shuffle(opts);o=dict(zip('ABCD',opts));r=c.prove({**q,'options':o},B,budget_ms=200);self.assertEqual(r['answer'],','.join(k for k,v in o.items() if v in true));n+=1
    print('CLAIM_PERMUTATIONS',n)
 def test_source_missing_and_issue(self):
    self.assertIsNone(c.prove(question(CASES[0]['raw']),EMPTY));self.assertIsNone(c.lookup('3.2','Đường kính ngoài','Sợi đơn chế độ',B));self.assertIsNone(c.lookup('3.2','Đường kính trong','Sợi đa chế độ: hệ số dốc',B))
 def test_units_and_numbers(self):
    self.assertIsNone(c.scalar('001'));self.assertIsNone(c.scalar('±10 V'));self.assertIsNone(c.scalar('2e3 V'))
    q=question(CASES[0]['raw']);self.assertIsNone(c.prove({**q,'options':{**q['options'],'A':'0,51 m'}},B));self.assertIsNone(c.prove({**q,'options':{**q['options'],'A':'0,51 MM'}},B))
 def test_unknown_scope(self):
    q=question(CASES[0]['raw']);self.assertIsNone(c.prove({**q,'question':q['question'].replace('3.1','9.9')},B));self.assertIsNone(c.prove({**q,'question':q['question']+' Nếu nhiệt độ tăng.'},B));self.assertIsNone(c.prove({**q,'description':'ảnh'},B))
 def test_unknown_cannot_be_hidden(self):
    q=question(CASES[3]['raw']);q['options']['A']='Đường kính dây (mm) của 24 bằng 100 mm; và Đường kính dây (mm) của 999 bằng 1 mm';self.assertIsNone(c.prove(q,B))
 def test_unknown_predicate(self):
    self.assertEqual(c.evaluate({'op':'eval'},'3.1',B)['state'],c.State.UNKNOWN);self.assertIsNone(c.compile_claim('Đường kính dây của 24 xấp xỉ 2 mm'))
 def test_timeout(self):self.assertIsNone(c.prove(question(CASES[0]['raw']),B,budget_ms=-1))
 def test_duplicate_answers(self):
    q=question(CASES[0]['raw']);q['options']['B']=q['options']['A'];self.assertIsNone(c.prove(q,B))
 def test_native_modes(self):
    a=CASES[0];q=question(a['raw']);item=split_sample(a['raw'])
    with patch.dict(os.environ,{'AI4I_V226_CLAIM_MODE':'guard'}):
      self.assertEqual(c.native_candidate(q,B)['status'],'unsupported');t=_scope.set(item)
      try:
        with contextlib.redirect_stdout(io.StringIO()):r=c.native_candidate(q,B)
        self.assertEqual(r['answer'],answer(a));self.assertEqual(r['rule'],'v226_claim_table')
        with patch.dict(os.environ,{'AI4I_V226_CLAIM_MODE':'shadow'}),contextlib.redirect_stdout(io.StringIO()) as out:
          self.assertEqual(c.native_candidate(q,B)['status'],'unsupported');self.assertIn('V226_CLAIM_SHADOW',out.getvalue())
        with patch.dict(os.environ,{'AI4I_V226_CLAIM_MODE':'off'}):self.assertEqual(c.native_candidate(q,B)['status'],'unsupported')
      finally:_scope.reset(t)
 def test_source_sweep(self):
    count=0;nums,idx=c.index()
    for num,ids in nums.items():
      if len(ids)!=1:continue
      for tid,row,h in idx:
        if tid!=ids[0]:continue
        hit=c.lookup(num,row,h,B)
        if not hit:continue
        count+=1;self.assertTrue(hit['source']['block_ids']);self.assertIsNone(c.lookup(num,row,h,EMPTY))
    self.assertGreaterEqual(count,40);print('CLAIM_ELIGIBLE_NUMERIC_CELLS',count)
if __name__=='__main__':unittest.main(verbosity=2)
