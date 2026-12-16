import unittest,copy
from collections import Counter
import numpy as np
from audit296 import audit,repair,REPAIRS
from fullbook.compiler.universal_knowledge import knowledge
from fullbook.compiler.universal_reasoner import Engine
from generalized295 import evaluate
from ontology295 import Catalogue
from eval295 import sweep_cases
from global296 import Index,catalogue,fingerprint,metrics
from eval296 import probes
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.rows,cls.j,cls.old,cls.inv,cls.k,cls.b=audit();cls.cards=catalogue(cls.rows);cls.idx=Index(cls.cards)
 def test_audit(self):
    self.assertEqual(Counter(r['kind'] for r in self.rows),{'facts':213,'relationships':140,'table_cells':1660,'formulas':82,'constraints':319});self.assertEqual(len(self.j),3);self.assertEqual(self.inv['ready_groups'],42);self.assertEqual(self.inv['ready_records'],47)
 def test_raw_unchanged(self):
    for j in self.j:
        r=self.k.rows[('facts',j['id'])];self.assertEqual(r.raw['value'],j['original']);self.assertLess(r.quantity.value,0);self.assertIsNone(knowledge().rows[('facts',j['id'])].quantity);self.assertFalse(r.automatic_answer_allowed)
 def test_missing_binding(self):
    b={'matched_blocks':frozenset(),'matched_assets':frozenset()};k,j=repair(knowledge(),b);self.assertFalse(j);self.assertTrue(all(k.rows[('facts',i)].quantity is None for i in REPAIRS));self.assertEqual(Catalogue(k).inventory(b)['ready_groups'],0)
 def test_scope_sweep(self):
    e=Engine(self.k);cat=Catalogue(self.k);cases=sweep_cases(e,self.inv);self.assertEqual(len(cases),42)
    for c in cases:
        r=evaluate(c['raw'],self.b,e,cat);self.assertEqual(r['candidate'],'A',c['id']);self.assertFalse(r['automatic_answer_allowed'])
 def test_index(self):
    self.assertEqual(len(self.cards),4044);self.assertEqual(len(self.idx.by),4044);self.assertTrue(all(x['navigation_only'] and x['automatic_answer_allowed'] is False for x in self.cards));self.assertEqual(fingerprint(self.cards),fingerprint(catalogue(self.rows)));self.assertEqual(len(probes()),54)
 def test_rank(self):
    for p in probes():
        r=self.idx.lexical(p['query']);g=self.idx.expand(r[:20],r);self.assertLessEqual(len(g),24);self.assertEqual(len(g),len({i for i,_ in g}));self.assertTrue(all(i in self.idx.by for i,_ in g))
 def test_dense_fusion(self):
    v=np.zeros((len(self.cards),2),np.float32);v[3]=[1,0];v[5]=[.5,0];r=self.idx.dense(np.array([1,0]),v);self.assertEqual(r[0][0],self.cards[3]['id']);f=self.idx.fusion(r,r,k=24);self.assertEqual(f[0][0],r[0][0]);self.assertRaises(ValueError,self.idx.dense,np.array([1,0]),v[:1]);self.assertRaises(ValueError,self.idx.fusion,[(r[0][0],1),(r[0][0],2)])
 def test_quarantine(self):
    self.assertTrue(any(x['tier']=='quarantine' for x in self.cards));self.assertTrue(all(not x['automatic_answer_allowed'] for x in self.cards if x['tier']=='quarantine'))
 def test_manual_reviews(self):
    from manual_review296 import review
    r=review();self.assertEqual(len(r),8);self.assertTrue(all(x['existing_gate_unchanged'] and not x['automatic_answer_allowed'] for x in r))
 def test_mock_neural_batches(self):
    try:import torch
    except ImportError:self.skipTest('torch unavailable')
    from types import SimpleNamespace
    from neural296 import embed,rerank
    class Tok:
        def __call__(self,rows,*args,**kwargs):
            if kwargs.get('return_length'):return {'length':[2]*len(rows)}
            return {'input_ids':torch.tensor([[1,2]]*len(rows)),'attention_mask':torch.ones(len(rows),2,dtype=torch.long)}
    class Mod:
        def __call__(self,input_ids,attention_mask):
            n=len(input_ids);return SimpleNamespace(last_hidden_state=torch.ones(n,2,384),logits=torch.arange(n,dtype=torch.float32).reshape(n,1))
    m=SimpleNamespace(tokenizer=Tok(),model=Mod(),device='cpu');v,t=embed(m,['a']*35,'passage: ');self.assertEqual(v.shape,(35,384));self.assertEqual(t,0)
    r,t=rerank(m,'q',self.cards[:24]);self.assertEqual(len(r),24);self.assertEqual({k for k,_ in r},{c['id'] for c in self.cards[:24]});self.assertEqual(t,0)
if __name__=='__main__':unittest.main(verbosity=2)
