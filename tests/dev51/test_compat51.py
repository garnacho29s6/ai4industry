import os,sys,unittest,threading
from pathlib import Path
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','image_app','tests/dev34','tests/dev32','tests/dev31','tests/dev30','tools'):sys.path.insert(0,str(ROOT/p))
from compat51 import make_view
from sample_parser import split_sample
from test_dev34 import Tests as Prior
from dev30_shadow.gate34 import ReliabilityGate

class CompatTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    Prior.setUpClass();cls.s=Prior.s;cls.raw=Prior.q
 @classmethod
 def tearDownClass(cls):Prior.tearDownClass()
 def fixture(self,raw=None):
    raw=raw or self.raw
    (_,kind),stem,opts=split_sample(raw)
    q={'question':stem,'question_type':kind,'options':opts}
    fake='legacy '+stem+' '+' '.join(k+'. '+v for k,v in opts.items())
    return fake,q
 def view(self,fake,q,**kw):
    return make_view(fake,parse=lambda _: (q,None,{}),validate=kw.pop('validate',lambda x:x),bounds=kw.pop('bounds',lambda *_:(1,1)),analyze=kw.pop('analyze',lambda *x:(q['question_type'],None,None)))
 def test_explicit_unchanged(self):
    p=Mock(side_effect=AssertionError);self.assertEqual(make_view(self.raw,parse=p),(self.raw,None,'explicit'));p.assert_not_called()
 def test_legacy_roundtrip_same_proof(self):
    fake,q=self.fixture();view,v,why=self.view(fake,q);self.assertEqual(why,'normalized');self.assertEqual(split_sample(view),split_sample(self.raw));self.assertEqual(self.s.inspect(view)['candidate'],self.s.inspect(self.raw)['candidate'])
 def test_reject_descriptions_labels_mutation(self):
    fake,q=self.fixture()
    for alt in [dict(q,description='hình đính kèm'),dict(q,images=['x']),dict(q,options={'A':'Đúng','B':'Đúng'}),dict(q,options={'A':'Sai','B':'Đúng'}),dict(q,question=q['question']+'\n1 0 1')]:self.assertIsNone(self.view(fake,alt)[0])
    self.assertIsNone(self.view(fake,q,validate=lambda x:dict(x,question='changed'))[0]);self.assertIsNone(self.view(fake,q,bounds=lambda *_:(2,2))[0]);self.assertIsNone(self.view(fake,q,analyze=lambda *_:('multi_answer',None,None))[0])
 def test_reject_native_error(self):
    self.assertIsNone(make_view('legacy',parse=Mock(side_effect=ValueError))[0])
 def test_service_shadow_trial_fallback(self):
    import dev51_service as s
    fake,q=self.fixture();view,_,_=self.view(fake,q)
    obj=s.FinalService.__new__(s.FinalService);obj.visual_lock=threading.Lock();obj.guard_lock=threading.Lock();obj.request_lock=threading.Lock();obj.visual=None;obj.gate=ReliabilityGate(self.s,'trial',Mock(return_value={}));obj.compat_mode='trial'
    base=s.text_service.prior._original
    with patch.dict(os.environ,{'AI4I_DEV51_COMPAT':'trial','AI4I_DEV34_MODE':'trial'}),patch.object(s,'make_view',return_value=(view,q,'normalized')),patch.object(s,'original_output_ok',return_value=True),patch.object(base,'solve',return_value={'original':True}) as fallback:
        r=obj.solve(fake);self.assertEqual(r['route'],'DEV34_TEXT');fallback.assert_not_called()
        with patch.object(s,'original_output_ok',return_value=False):self.assertEqual(obj.solve(fake),{'original':True});fallback.assert_called_once_with(obj,fake)
        obj.compat_mode='shadow';self.assertEqual(obj.solve(fake),{'original':True});self.assertEqual(fallback.call_count,2)
        self.assertEqual(obj.gate.mode,'trial')
 def test_no_view_original_fallback_once(self):
    import dev51_service as s
    obj=s.FinalService.__new__(s.FinalService);obj.visual_lock=threading.Lock();obj.guard_lock=threading.Lock();obj.request_lock=threading.Lock();obj.visual=None;obj.gate=None;obj.compat_mode='trial'
    with patch.dict(os.environ,{'AI4I_DEV51_COMPAT':'trial'}),patch.object(s,'make_view',return_value=(None,None,'native_reject')),patch.object(s.text_service.prior._original,'solve',return_value={'original':True}) as f:
        self.assertEqual(obj.solve('raw'),{'original':True});f.assert_called_once_with(obj,'raw')
if __name__=='__main__':raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CompatTests)).wasSuccessful())
