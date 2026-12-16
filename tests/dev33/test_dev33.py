import sys,unittest,copy,itertools,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tests/dev32','tools'):sys.path.insert(0,str(ROOT/p))
from test_dev32 import Tests as Prior
from test_dev31 import raw,tf
from challenge33 import CASES,BAD,FREE,A,B,C,D,E
from dev30_shadow.neural33 import NeuralPlanner
from dev30_shadow.integration import canonical
from sample_parser import split_sample

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    Prior.setUpClass();cls.s=Prior.s;cls.bind=Prior.bind;cls.p=NeuralPlanner(cls.s.prop)
 @classmethod
 def tearDownClass(cls):Prior.tearDownClass()
 def proposals(self,q,mode='exact'):
    try:_,_,_,qs=self.p.prepare(q)
    except ValueError:return {}
    return {i:(self.p.exact_pool(x) if mode=='exact' else self.p.lexical(x,8)) for i,x in qs.items()}
 def check(self,q,g,proposals=None,bind=None,**kw):
    p=self.proposals(q) if proposals is None else proposals;r=self.p.evaluate(q,self.bind if bind is None else bind,p,**kw);(_,kind),_,opts=split_sample(q);self.assertEqual(canonical(r['candidate'],kind,opts),g,(q,r));self.assertFalse(r['automatic_answer_allowed']);return r
 def test_source_led(self):
    for q,g in CASES:self.check(q,g)
    print('source-led cases',len(CASES))
 def test_adversarial(self):
    for q in BAD:self.check(q,None,proposals=self.proposals(q,'lexical'))
    print('adversarial',len(BAD))
 def test_permutations(self):
    n=0
    for q,g in CASES:
        (_,kind),stem,opts=split_sample(q)
        if kind=='true_false':continue
        for perm in itertools.permutations(opts):
            self.check(raw(stem,[opts[k] for k in perm],kind),''.join(k for k,v in zip('ABCD',perm) if v in g));n+=1
    print('permutations',n)
 def test_source_and_wrong_hypotheses(self):
    n=0
    for q,g in CASES:
        r=self.check(q,g);p=self.proposals(q)
        self.check(q,None,proposals={i:[] for i in p});self.check(q,None,evidence_pool=[]);n+=2
        for i,ids in p.items():
            wrong=next(k for k in self.p.cards if k not in ids);bad=dict(p);bad[i]=[wrong];self.check(q,None,proposals=bad);n+=1
            bad[i]=[wrong]+ids;self.check(q,g,proposals=bad);n+=1
        for b in {x['block'] for v in r['checks'].values() for x in v['evidence'] if 'block' in x}:
            self.check(q,None,bind=dict(self.bind,mismatched_blocks={b}));n+=1
    print('source/pool/wrong hypothesis controls',n)
 def test_free_paraphrase_safety(self):
    for q,g in FREE:
        r=self.p.evaluate(q,self.bind,self.proposals(q,'lexical'));self.assertIn(r['candidate'],(None,g),q)
 def test_shadow_adapter(self):
    from dev30_shadow.neural33 import NeuralShadow
    n=NeuralShadow(self.s);q=tf(A);base={'valid':True,'canonical_answer':False,'answer':'S','route':'R1'};prev=copy.deepcopy(base)
    r=n.inspect(q,self.proposals(q),base);self.assertEqual(r['candidate'],'A');self.assertEqual(base,prev);self.assertFalse(r['automatic_answer_allowed']);self.assertFalse(r['agreement'])
    r=n.inspect(q,self.proposals(q),dict(base,visual_tokens=1));self.assertIsNone(r['candidate'])
    q0=tf('Trong CAN cổ điển, Remote Frame dùng để yêu cầu dữ liệu');self.assertEqual(n.inspect(q0,{},base)['candidate'],'A')
    with self.assertRaises(ValueError):n.inspect(q,{},existing={'raw_sha256':'bad'})
 def test_budget_identity(self):
    q=tf(A);p=self.proposals(q);i=next(iter(p));self.check(q,None,proposals={i:['bad']});self.check(q,None,proposals={'bad':p[i]});self.check(q,None,proposals={i:p[i]*2});self.check(q,None,budget_ms=0);self.check(q,None,proposals={i:list(self.p.cards)[:25]});self.check(q,None,budget_ms=float('nan'))
 def test_no_gold_worker_contract(self):
    self.assertEqual(len(self.p.cards),93);self.assertTrue(all(set(c)=={'id','text'} for c in self.p.cards.values()));self.assertTrue(all(set(self.p.prepare(q)[3])==set(self.proposals(q)) for q,g in CASES))
 def test_ambiguity(self):
    q=tf(A);p=self.proposals(q);i=next(iter(p));from dev30_shadow.neural33 import equivalent_form
    key=equivalent_form(self.p.prepare(q)[3][i]);orig=self.p.index[key].copy();self.p.index[key].add((next(iter(self.p.cards)),('leaf','r002a',False)))
    try:self.check(q,None,proposals=p)
    finally:self.p.index[key]=orig
if __name__=='__main__':
 # Do not import prior unittest suite into this module's discovery.
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests);raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
