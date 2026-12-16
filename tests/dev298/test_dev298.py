import unittest,copy,json
from pathlib import Path
from hybrid298 import Hybrid,CATALOGUE_SHA
from compiler298 import Compiler
from fixtures298 import fixtures,raw
from audit296 import audit
from global296 import catalogue
from fullbook.bridge import blocks
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.c=Compiler();cls.fs=fixtures(cls.c.v);cls.binding={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()};cls.h=Hybrid(catalogue(audit()[0]))
 def test_reachability(self):
    self.assertEqual(len(self.fs),121)
    for c in self.fs:
        r=self.c.evaluate(raw(c),self.binding);self.assertEqual(r['candidate'],'A',(c,r));self.assertEqual(set(r['matched_records'].values()),{c['record']});self.assertFalse(r['automatic_answer_allowed'])
 def test_swap_negation(self):
    n=0
    for c in self.fs:
        for sw,neg in [(False,False),(True,False),(False,True),(True,True)]:
            r=self.c.evaluate(raw(c,sw,neg),self.binding);self.assertEqual(r['candidate'],'B' if sw^neg else 'A',(c,r));n+=1
    print('DEV298_POLARITY',n)
 def test_binding_and_pool(self):
    n=0
    for c in self.fs:
        q=raw(c);self.assertIsNone(self.c.evaluate(q,{'matched_blocks':set()},[c['record']])['candidate']);self.assertIsNone(self.c.evaluate(q,self.binding,[])['candidate']);self.assertEqual(self.c.evaluate(q,self.binding,[c['record']])['candidate'],'A');self.assertIsNone(self.c.evaluate(q,self.binding|{'mismatched_blocks':set(c['blocks'])},[c['record']])['candidate']);self.assertIsNone(self.c.evaluate(q,self.binding,[c['record']],0)['candidate']);n+=4
    print('DEV298_REJECTIONS',n)
 def test_adversarial(self):
    c=next(x for x in self.fs if 'nguồn kiểu IV; tổng dòng 250 mA; tiết diện 0.8 mm²' in x['stem'] and x['attribute']=='cable length limit');q=raw(c)
    for bad in [q.replace('; tiết diện 0.8 mm²',''),q.replace('250 mA','200 mA'),q.replace('chiều dài cáp tối đa','chiều dài lớp vỏ cáp tối đa'),q.replace('nguồn kiểu IV','nguồn kiểu IV hoặc III'),q.replace('bảng 2.7','bảng 2.6'),q.replace('giá trị nào đúng','giá trị nào có thể đúng'),q.replace('1300 m','1300 Hz'),q.replace('B. '+c['b'],'B. 1,3 km')]:
        self.assertIsNone(self.c.evaluate(bad,self.binding)['candidate'],bad)
    q=raw(next(x for x in self.fs if x['attribute']=='wire gauge'));self.assertIsNone(self.c.evaluate(q.replace('A. 18','A. 18 trạm'),self.binding)['candidate'])
    q=raw(next(x for x in self.fs if '±' in x['a']));self.assertIsNone(self.c.evaluate(q.replace('±',''),self.binding)['candidate'])
 def test_ranks(self):
    l=self.h.index.lexical('định danh CAN');ids=list(self.h.index.by);d=[(i,1-j/100) for j,i in enumerate(ids[:50])];r=self.h.candidates(l,d,lambda p:list(reversed(p)))
    self.assertTrue(set(i for i,_ in d[:24])<=set(r['pool']));self.assertEqual(r['ranked24'][0],r['rrf_graph'][0]);self.assertTrue(r['bge_used']);self.assertLessEqual(len(r['pool']),82)
    with self.assertRaises(ValueError):self.h.candidates(l,d,lambda p:p[:-1])
    with self.assertRaises(ValueError):self.h.candidates(l,[(ids[0],float('nan'))])
    with self.assertRaises(ValueError):self.h.candidates(l,[(ids[0],1),(ids[0],0)])
 def test_callback_query_only(self):
    c=self.fs[0];q=raw(c);claims,k,n,query=self.c.compile(q);self.assertNotIn('\nA.',query);seen=[]
    r=self.h.retrieve(query,lambda s:(seen.append(s) or []));self.assertEqual(seen,[c['stem']]);self.assertFalse(r['automatic_answer_allowed'])
 def test_unified_source_gate(self):
    from planner298 import Planner
    from replay import read_cases
    p=Planner(self.h.index.cards);c=self.fs[0];q=raw(c)
    self.assertIsNone(p.evaluate(q,{'matched_blocks':set()},retrieval=True,dense_fn=lambda _: [(c['record'],1.0)])['candidate'])
    old=next(c for c in read_cases() if c['answer'] is not None)
    self.assertIsNone(p.evaluate(old['raw'],{'matched_blocks':set()})['candidate'])
    self.assertIsNone(p.evaluate(q,self.binding,retrieval=True,dense_fn=lambda _: [('invented',1.0)])['candidate'])
 def test_catalogue_mutation(self):
    cards=copy.deepcopy(self.h.index.cards);cards[0]['text']+=' modified'
    with self.assertRaises(ValueError):Hybrid(cards)
if __name__=='__main__':unittest.main(verbosity=2)
