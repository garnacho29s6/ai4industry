import sys,unittest,copy,math,os
from pathlib import Path
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tests/dev32','tools','image_app'):sys.path.insert(0,str(ROOT/p))
from test_dev32 import Tests as Prior
from dev30_shadow.gate34 import authorize,ReliabilityGate,response,layout
from cases34 import DEV,BAD
from test_dev31 import tf
from cases30 import canonical
from sample_parser import split_sample
from run_dev32_gpu import display_canonical

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    Prior.setUpClass();cls.s=Prior.s;cls.q=next(c['raw'] for c in Prior.proof if c['id']=='logic-10-neg');cls.p=cls.s.inspect(cls.q);assert authorize(cls.q,cls.p,cls.s.binding)[0]=='B'
 @classmethod
 def tearDownClass(cls):Prior.tearDownClass()
 def test_default_shadow_off(self):
    base={'answer':'Đ'};f=Mock(return_value=base);native=Mock()
    for mode in ('off','shadow','unknown'):
        gate=ReliabilityGate(self.s,mode,native);self.assertIs(gate.run(self.q,f),base);self.assertFalse(gate.last['served'])
    self.assertEqual(f.call_count,3);native.assert_not_called()
 def test_trial_response_contract(self):
    f=Mock();native=Mock(return_value={'parser_policy':'structured_tii_advisory','tii_effective_mode':'shadow'});gate=ReliabilityGate(self.s,'trial',native);r=gate.run(self.q,f)
    self.assertTrue(gate.last['served']);self.assertEqual(r['answer'],'S');self.assertEqual(r['canonical_answer'],'False');f.assert_not_called();native.assert_called_once_with(self.q,'B')
    for q,g in DEV:
        v,_=authorize(q,self.s.inspect(q),self.s.binding)
        if v is None:continue
        r=response(q,v,.01);(_,kind),_,opts=split_sample(q);self.assertEqual(canonical(r['canonical_answer'],kind,opts),g);self.assertEqual(display_canonical(r['answer'],kind,opts,canonical),g)
 def test_parser_failure_breaker(self):
    base={};f=Mock(return_value=base);n=Mock(side_effect=RuntimeError('native mismatch'));gate=ReliabilityGate(self.s,'trial',n)
    self.assertIs(gate.run(self.q,f),base);self.assertTrue(gate.tripped);self.assertIs(gate.run(self.q,f),base);self.assertEqual(n.call_count,1);self.assertEqual(f.call_count,2)
 def test_planner_failure_breaker(self):
    s=Mock();s.inspect.side_effect=RuntimeError('failure');f=Mock(return_value={'valid':False});gate=ReliabilityGate(s,'trial',Mock());self.assertFalse(gate.run(self.q,f)['valid']);self.assertTrue(gate.tripped);gate.run(self.q,f);self.assertEqual(s.inspect.call_count,1)
 def test_malformed_and_visual_fallback(self):
    f=Mock(return_value={});n=Mock();g=ReliabilityGate(self.s,'trial',n)
    for q in ['bad',self.q.replace('A. Đúng','A. '),self.q.replace('A. Đúng','A. Đúng theo hình 4.2'),*BAD]:
        self.assertFalse(g.run(q,f));self.assertFalse(g.last['served'],q)
    self.assertFalse(g.tripped);n.assert_not_called()
 def test_proof_tampering(self):
    for key,value in [('candidate','A'),('raw_sha256','bad'),('model_calls',1),('automatic_answer_allowed',True),('latency_ms',200),('latency_ms',float('nan')),('route','neural33_shadow'),('reason','bad'),('proof_ids',[])]:
        p=dict(self.p,**{key:value});self.assertIsNone(authorize(self.q,p,self.s.binding)[0],key)
    for mutation in ('missing','unknown','evidence','record','block'):
        p=copy.deepcopy(self.p);c=p['checks']['A']
        if mutation=='missing':p['checks'].pop('B')
        elif mutation=='unknown':c['state']='UNKNOWN'
        elif mutation=='evidence':c['evidence']=[]
        elif mutation=='record':c['evidence'][0]['id']='invented'
        else:c['evidence'][0]['source']['block_ids']=['invented']
        self.assertIsNone(authorize(self.q,p,self.s.binding)[0],mutation)
 def test_binding(self):
    b=dict(self.s.binding,matched_blocks=frozenset());self.assertIsNone(authorize(self.q,self.p,b)[0]);b=dict(self.s.binding,mismatched_blocks=self.s.binding['matched_blocks']);self.assertIsNone(authorize(self.q,self.p,b)[0])
 def test_budget(self):
    f=Mock(return_value={});g=ReliabilityGate(self.s,'trial',Mock())
    with patch('dev30_shadow.gate34.time.perf_counter',side_effect=[0,.4,.4]):self.assertEqual(g.run(self.q,f),{});self.assertEqual(g.last['reason'],'total_budget')
 def test_baseline_exception_not_swallowed(self):
    g=ReliabilityGate(self.s,'off');f=Mock(side_effect=ValueError('native error'))
    with self.assertRaisesRegex(ValueError,'native error'):g.run(self.q,f)
 def test_service_rollback_and_isolation(self):
    try:import service
    except ImportError as e:self.skipTest("host ASGI dependencies absent: "+str(e))
    orig=service.Service
    with patch.object(orig,'__init__',lambda s,ai:setattr(s,'fullbook_binding',None)),patch.object(orig,'solve',return_value={'baseline':True}) as f,patch.dict(os.environ,{'AI4I_DEV34_MODE':'off'}):
        import dev34_service
        svc=dev34_service.GuardService(None);self.assertEqual(svc.solve(self.q),{'baseline':True});svc.gate=ReliabilityGate(self.s,'trial',Mock())
        self.assertEqual(svc.solve(self.q),{'baseline':True})
        with patch.dict(os.environ,{'AI4I_DEV34_MODE':'shadow'}):self.assertEqual(svc.solve(self.q),{'baseline':True});self.assertEqual(svc.gate.mode,'shadow')
        with patch.dict(os.environ,{'AI4I_DEV34_MODE':'trial'}):self.assertEqual(svc.solve(self.q),{'baseline':True});self.assertEqual(svc.gate.mode,'shadow')
    service.Service=orig
if __name__=='__main__':raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful())
