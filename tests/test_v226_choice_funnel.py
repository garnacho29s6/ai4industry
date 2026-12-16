"""CPU tests use mocked scores; do not measure Qwen accuracy."""
import json,math,os,time,unittest
from unittest.mock import patch
from types import SimpleNamespace
from fullbook.compiler import choice_funnel as cf

OPTS={'A':'alpha','B':'beta','C':'gamma','D':'delta'}
RAW='Câu 1. (Chọn nhiều đáp án)\nChọn các ký hiệu hợp lệ?\n'+'\n'.join(f'{k}. {v}' for k,v in OPTS.items())
Q={'question':'Chọn các ký hiệu hợp lệ?','question_type':'multi_answer','options':OPTS}
BASE={'valid':True,'route':'OWC','method':'primary','canonical_answer':'A,D','answer':'A,D','visual_tokens':0,'image_assets':[]}
CTX={'choice_input':(Q,'source context')}
class MockScorer:
    def __init__(self,truth=('alpha','beta','delta')):self.truth=set(truth);self.calls=0
    def __call__(self,prompt,labels):
        self.calls+=1;data=json.loads(prompt.splitlines()[-1]);keys=list(labels)
        if 'decision' in data:
            select=data['option'] in self.truth
            key=next(k for k,v in data['decision'].items() if (v=='CHỌN')==select)
        else:
            key=next((k for k,v in data['remaining'].items() if v in self.truth),keys[-1])
        p={k:.1/(len(keys)-1) for k in keys};p[key]=.9
        return p,.8

def valid(c,item,q):return ','.join(c),','.join(c)
class ChoiceTests(unittest.TestCase):
    def test_logits(self):self.assertAlmostEqual(cf.normalized_logits({'A':1001,'B':1000})['A'],1/(1+math.exp(-1)))
    def test_binary(self):self.assertEqual(cf.binary('q','context',OPTS,MockScorer(),cf.Config())['candidate'],'ABD')
    def test_funnel(self):
        r=cf.funnel('q','context',OPTS,MockScorer(),cf.Config());self.assertEqual(r['candidate'],'ABD');self.assertEqual(r['stop_reason'],'NOTA');self.assertEqual(len(r['steps']),4)
    def test_hybrid(self):self.assertEqual(cf.compare('q','context',OPTS,MockScorer())['hybrid']['candidate'],'ABD')
    def test_permutation(self):
        x={'A':'gamma','B':'delta','C':'alpha','D':'beta'};self.assertEqual(cf.compare('q','context',x,MockScorer())['hybrid']['candidate'],'BCD')
    def test_all(self):self.assertEqual(cf.compare('q','context',OPTS,MockScorer(OPTS.values()))['hybrid']['candidate'],'ABCD')
    def test_single_count(self):self.assertIsNone(cf.compare('q','context',OPTS,MockScorer(['alpha']))['hybrid']['candidate'])
    def test_empty(self):self.assertIsNone(cf.funnel('q','context',OPTS,MockScorer([]),cf.Config())['candidate'])
    def test_low_mass(self):self.assertEqual(cf.funnel('q','context',OPTS,lambda p,ls:({k:1/len(ls) for k in ls},.01),cf.Config())['reason'],'low label token mass')
    def test_binary_label_bias(self):self.assertIsNone(cf.binary('q','context',OPTS,lambda p,ls:({'A':.9,'B':.1},.9),cf.Config())['candidate'])
    def test_stop_uncertain(self):
        r=cf.funnel('q','context',OPTS,lambda p,ls:({k:(.4 if k==ls[-1] else .6/(len(ls)-1)) for k in ls},.9),cf.Config());self.assertIsNone(r['candidate'])
    def test_nan(self):self.assertEqual(cf.funnel('q','context',OPTS,lambda p,ls:({k:float('nan') for k in ls},.9),cf.Config())['status'],'abstain')
    def test_six_options(self):
        opts={**OPTS,'E':'epsilon','F':'phi'};r=cf.compare('q','context',opts,MockScorer(['epsilon','phi','alpha']));self.assertEqual(r['hybrid']['candidate'],'AEF');self.assertEqual(r['funnel']['steps'][0]['stop_label'],'G')
    def test_negative_requirement_retained(self):
        prompt=cf._binary_prompt('Chọn những câu SAI?','context','abc',False);self.assertIn('Chọn những câu SAI?',prompt);self.assertIn('yêu cầu chọn',prompt)
    def test_default_off(self):
        with patch.dict(os.environ,{'AI4I_V226_CHOICE':'off'}):self.assertEqual(cf.experiment(RAW,BASE,CTX,None),(BASE,None))
    def test_compare_preserves(self):
        r,report=cf.experiment(RAW,BASE,CTX,None,mode='compare',score=MockScorer(),validate=valid);self.assertIs(r,BASE);self.assertEqual(report['methods']['hybrid']['candidate'],'ABD');self.assertFalse(report.get('applied',False))
    def test_explicit_apply(self):
        r,rep=cf.experiment(RAW,BASE,CTX,None,mode='hybrid',score=MockScorer(),validate=valid);self.assertEqual(r['canonical_answer'],'A,B,D');self.assertEqual(BASE['canonical_answer'],'A,D');self.assertTrue(rep['applied'])
    def test_native_reject(self):
        r,_=cf.experiment(RAW,BASE,CTX,None,mode='hybrid',score=MockScorer(),validate=lambda *x:None);self.assertIs(r,BASE)
    def test_context_conflict(self):self.assertIsNone(cf.eligible(RAW,BASE,{**CTX,'choice_conflict':True}))
    def test_skip_routes(self):
        for x in [{'route':'R1'},{'method':'calculation'},{'visual_tokens':100},{'image_assets':['x']},{'valid':False}]:self.assertIsNone(cf.eligible(RAW,{**BASE,**x},CTX))
    def test_capture(self):
        ctx={}
        with patch.dict(os.environ,{'AI4I_V226_CHOICE':'compare'}):
            cf.capture(Q,'rag','OWC',ctx);cf.capture(Q,'rag','OWC',ctx);self.assertFalse(ctx.get('choice_conflict',False));cf.capture(Q,'other','OWC',ctx);self.assertTrue(ctx['choice_conflict'])
    def test_wrong_context(self):self.assertIsNone(cf.eligible(RAW,BASE,{'choice_input':({**Q,'question':'Khác?'},'rag')}))
    def test_budget(self):
        s=cf.ResidentScorer(None,cf.Config(),time.monotonic()-1)
        with self.assertRaises(cf.Abstain):s('p',['A','B'])
    def test_resident_raw_logit_adapter(self):
        import torch
        class Tokenizer:
            chat_template='fake';all_special_ids=[0]
            def encode(self,s,**kw):return [1 if s.strip()=='A' else 2]
            def decode(self,x):return 'A' if x==[1] else 'B'
            def apply_chat_template(self,*a,**kw):return 'fake assistant\n'
            def __call__(self,s,**kw):self.text=s;return {'input_ids':torch.tensor([[1,2]]),'attention_mask':torch.ones((1,2),dtype=torch.long)}
        class Model:
            def get_input_embeddings(self):return SimpleNamespace(weight=torch.zeros(1))
            def generate(self,**kw):
                assert kw['max_new_tokens']==1 and kw['output_logits'] and not kw['do_sample'];return SimpleNamespace(logits=(torch.tensor([[0.,4.,1.]]),))
        tok=Tokenizer();s=cf.ResidentScorer(SimpleNamespace(model=Model(),processor=SimpleNamespace(tokenizer=tok)),cf.Config(),time.monotonic()+10);p,m=s('q',['A','B']);self.assertGreater(p['A'],.9);self.assertGreater(m,.9);self.assertEqual(s.calls,1);self.assertTrue(tok.text.endswith('FINAL:'))
if __name__=='__main__':unittest.main(verbosity=2)
