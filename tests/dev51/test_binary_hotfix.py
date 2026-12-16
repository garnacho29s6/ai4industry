import os,sys,unittest,threading
from pathlib import Path
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','image_app','tests/dev51','tests/dev34','tests/dev32','tests/dev31','tests/dev30','tests/dev40','tools'):sys.path.insert(0,str(ROOT/p))
from compat51 import make_view
from sample_parser import split_sample
from gate52 import CalcGate
from fullbook.bridge import blocks
from dev40_visual.gate import VisualGate
from cases40 import cases
from dev40_visual.planner import VisualPlanner
import json

class Hotfix(unittest.TestCase):
    def setUp(self):
        self.stem='Một byte gồm 8 bit.'
        self.raw='[Đúng/Sai] '+self.stem+' A. Đúng B. Sai'
        self.q={'question':'tf '+self.stem,'question_type':'true_false','options':{'A':'Đúng','B':'Sai'}}
    def test_binary_exact(self):
        guard=Mock(side_effect=ValueError('legacy guard'))
        v,q,reason=make_view(self.raw,parse=guard,parse_legacy=Mock(return_value=self.q))
        self.assertEqual(reason,'normalized_explicit_binary');self.assertEqual(split_sample(v)[1:],(self.stem,self.q['options']));self.assertIs(q,self.q);guard.assert_not_called()
    def test_binary_rejects_mutation(self):
        for q in [dict(self.q,question='khác'),dict(self.q,question_type='single_choice'),dict(self.q,options={'A':'Sai','B':'Đúng'}),dict(self.q,description='ảnh')]:
            self.assertIsNone(make_view(self.raw,parse_legacy=lambda _:q)[0])
        for raw in [self.raw.replace('A. Đúng B. Sai','A. Sai B. Đúng'),self.raw.replace('Một byte','A. Một byte'),self.raw.replace('Một byte','ZzQoptionA Một byte'),self.raw.replace('Một byte','Một | byte'),self.raw+' C. khác']:
            self.assertIsNone(make_view(raw,parse=Mock(side_effect=ValueError),parse_legacy=lambda _:self.q)[0])
        self.assertIsNone(make_view(self.raw,parse_legacy=Mock(side_effect=ValueError))[0])
    def test_guarded_binary_calculation(self):
        # Generic existing formula; explicit header is round-tripped, native gate required.
        # Test gate directly with existing independent bit-chain contract elsewhere;
        # binary safety verified by actual service adapter boundary with a mock gate.
        import dev51_service as s
        q=self.q;v,_,_=make_view(self.raw,parse_legacy=lambda _:q)
        obj=s.FinalService.__new__(s.FinalService);obj.visual_lock=threading.Lock();obj.guard_lock=threading.Lock();obj.request_lock=threading.Lock();obj.visual=None;obj.gate=None;obj.compat_mode='trial';obj.calc52=Mock();obj.calc52.mode='trial';obj.calc52.last={'eligible':True};obj.calc52.run.return_value={'route':'DEV52_CALC','canonical_answer':'True','answer':'Đ'}
        with patch.dict(os.environ,{'AI4I_DEV51_COMPAT':'trial','AI4I_DEV52_MODE':'trial'}),patch.object(s,'make_view',return_value=(v,q,'normalized_explicit_binary')),patch.object(s,'original_output_ok',return_value=False),patch.object(s.text_service.prior._original,'solve',return_value={'original':True}) as f:
            self.assertEqual(obj.solve(self.raw),{'original':True});f.assert_called_once_with(obj,self.raw)
        with patch.dict(os.environ,{'AI4I_DEV51_COMPAT':'shadow','AI4I_DEV52_MODE':'trial'}),patch.object(s,'make_view',return_value=(v,q,'normalized_explicit_binary')):
            obj.calc52.run.return_value=None;obj._route(self.raw);self.assertFalse(obj.calc52.run.call_args.kwargs['allow_trial'])
    def test_visual_reasons_and_shadow_eligibility(self):
        review=json.loads((ROOT/'overlay/dev40_visual/review.json').read_text());p=VisualPlanner({'matched_assets':set(review['assets'])});q=cases()[0]['raw'];f=Mock(return_value=None);native=Mock(return_value={})
        g=VisualGate(p,'trial',native);g.run('Câu 1. (Đúng/sai)\nQuan sát Hình 2.23.\nA. Đúng\nB. Sai',f);self.assertEqual(g.last['reason'],'no_explicit_figure_layout');self.assertEqual(g.last['mode'],'trial');native.assert_not_called()
        g=VisualGate(p,'off',native);g.run(q,f);self.assertEqual(g.last['reason'],'off');native.assert_not_called()
        g=VisualGate(p,'shadow',native);g.run(q,f);self.assertTrue(g.last['eligible']);self.assertFalse(g.last['served']);native.assert_not_called()
        g=VisualGate(p,'trial',native);self.assertEqual(g.run(q,f)['route'],'DEV40_VISUAL');self.assertTrue(g.last['eligible']);native.assert_called_once()
if __name__=='__main__':unittest.main(verbosity=2)
