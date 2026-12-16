"""Synthetic contract fixture; never claims to be the pinned FTReady runtime."""
import sys,types,re,json,time,unittest
from pathlib import Path
from unittest.mock import patch

def fixture():
    root=types.ModuleType('ai4industry');root.__path__=[]
    comp=types.ModuleType('ai4industry.competition');eng=types.ModuleType('ai4industry.engine');tii=types.ModuleType('ai4industry.tii_integration');score=types.ModuleType('ai4industry.scoring');policy=types.ModuleType('ai4industry.policy');prompt=types.ModuleType('ai4industry.prompt')
    for m in (comp,eng,tii,score,policy,prompt):setattr(root,m.__name__.split('.')[-1],m)
    sys.modules.update({m.__name__:m for m in (root,comp,eng,tii,score,policy,prompt)})
    comp.strip_type_tag=lambda s:re.sub(r'^\[(?:Một đáp án|Nhiều đáp án|Đúng/Sai)\]\s*','',s)
    comp.binary_options=lambda o:len(o)==2 and {v.strip().casefold() for v in o.values()}=={'đúng','sai'}
    def analyze(stem,options,default='single_choice'):
        if 'lựa chọn một' in stem.lower():return 'single_choice','conflicting_instructions',1
        return default,'configured_default',None if default=='multi_answer' else 1
    comp.analyze_type=analyze
    comp.selection_bounds=lambda s,o: (1,1) if 'lựa chọn một' in s.lower() else (2,len(o))
    comp.selection_intent=lambda s:'ordinary'
    comp.format_answer=lambda ans,q,style:ans
    def detailed(raw,default='single_choice'):
        m=re.fullmatch(r'(sc|ma|tf) (.*?)\? (.*)',raw,re.S)
        if not m:raise ValueError('native old parser rejected')
        opts=dict((x.upper(),v.strip()) for x,v in re.findall(r'([a-f]), (.*?)(?= [a-f], |$)',m[3]))
        return {'question':m[2]+'?','question_type':{'sc':'single_choice','ma':'multi_answer','tf':'true_false'}[m[1]],'options':opts},'quick_command',{}
    comp.parse_raw_detailed=detailed;tii.parse_raw_detailed=detailed
    comp.parse_raw=lambda raw,*a,**kw:comp.parse_raw_detailed(raw,*a,**kw)[:2]
    def parse_with_tii(raw,default='single_choice',mode='off',model=None):
        q,r,d=tii.parse_raw_detailed(raw,default)
        if mode=='off':return q,r,d
        if getattr(tii,'fault',False):raise RuntimeError('injected advisory failure')
        return q,r,{'tii':{'base_status':'accepted','status':'proposal','agreement':False,'boundary_agreement':False,'intent_agreement':True,'bounds_agreement':False,'stem':raw.split('\n')[0]+'\n'+q['question'],'options':q['options'],'intent':q['question_type'],'bounds':list(comp.selection_bounds(q['question'],q['options']))},'tii_mode':mode}
    tii.parse_with_tii=parse_with_tii
    eng.analyze_type=analyze
    def validate(q):
        kind,reason,count=eng.analyze_type(q['question'],q['options'],q['question_type'])
        if reason=='conflicting_instructions':raise ValueError('Invalid question type/count instructions: conflicting_instructions')
        return {**q,'question_type':kind}
    eng.validate_question=validate
    class AI:
        def predict_raw_with_trace(self,raw,*,default='single_choice',output_style='human',assist_on_ambiguity=True,tii_mode='off'):
            from ai4industry.competition import analyze_type,selection_bounds,format_answer
            from ai4industry.tii_integration import parse_with_tii
            q,r,d=parse_with_tii(raw,default,tii_mode)
            _,_,count=analyze_type(q['question'],q['options'],default)
            result=self.predict_with_trace(q)
            result.update(d);result['requested_answer_count']=count
            if q['question_type']=='multi_answer':result['selection_min'],result['selection_max']=selection_bounds(q['question'],q['options'])
            return result
        def predict_with_trace(self,q):
            q=validate(q);return {'valid':True,'answer':'A','raw':'FINAL: A'}
    eng.AI4Industry=AI
    score.parse=lambda s,q:s if s else None;policy.needs_vision=lambda q:False;prompt.extract_answer=lambda raw,q,cond:raw if 'FINAL:' in raw else None
    return root,comp,eng,tii
root,comp,eng,tii=fixture()
import sample_parser as sp
import reliability_v224 as rr
import calc_v224 as calc
sp.install()
class Tests(unittest.TestCase):
    def test_header_lock(self):
        for raw in sp.regression_prompts():
            q,p=sp.engine_probe(raw);item=sp.split_sample(raw)
            self.assertEqual(q['question_type'],item[0][1]);self.assertTrue(p['structured_layout_verified']);self.assertIsNone(p['validation_error'])
        r=sp.checked_predict(eng.AI4Industry(),sp.regression_prompts()[-2],tii_mode='guard');self.assertEqual((r['selection_min'],r['selection_max']),(2,4))
        self.assertEqual(comp.analyze_type('lựa chọn một thiết bị',{'A':'x','B':'y'},'true_false')[1],'conflicting_instructions')
    def test_advisory_fault(self):
        tii.fault=True
        try:
            q,p=sp.engine_probe(sp.regression_prompts()[0]);self.assertEqual(p['parser_policy'],'structured_tii_unavailable')
            with self.assertRaises(RuntimeError):tii.parse_with_tii('sc Test? a, x b, y','single_choice','guard')
        finally:tii.fault=False
    def test_malformed(self):
        for raw in ('Câu 1. (Chọn 1 đáp án)\nQ?\nA. X\nC. Y','Câu 2. (Chọn nhiều đáp án)\nQ?\nA. X\nA. Y','Câu 3. (Chọn 1 đáp án)\nQ?\nA. X\nB. '):
            with self.assertRaises(ValueError):sp.split_sample(raw)
    def test_output_recovery(self):
        item=sp.split_sample(sp.regression_prompts()[-2]);r={'valid':False,'attempts':[{'raw':'A:1 B:0 C:1 D:0'}]}
        self.assertEqual(rr.recover_trace(r,item,'human')['canonical_answer'],'A,C')
        r['attempts'].append({'raw':'FINAL: B,D'});self.assertFalse(rr.recover_trace(r,item,'human')['valid'])
        self.assertIsNone(rr.parse_explicit('A:1 B:0 C:0 D:0','multi_answer',item[2]))
        self.assertIsNone(rr.parse_explicit('A:1 B:1 C:0','multi_answer',item[2]))
    def test_bounded_retry(self):
        raw=sp.regression_prompts()[0];item=sp.split_sample(raw);q={'question':item[1],'question_type':item[0][1],'options':item[2]};calls=[]
        def f(*a):calls.append(a[-2]);return {'raw':'FINAL: B','hit_max_new_tokens':False}
        token=sp._scope.set(item);t=rr._retry.set(False)
        try:
            a={'raw':'repeat','hit_max_new_tokens':True};self.assertTrue(rr.generation_retry(f,None,q,{},'CALC',time.perf_counter()+30,a)['v224_retry_selected']);rr.generation_retry(f,None,q,{},'CALC',time.perf_counter()+30,a);self.assertEqual(calls,['R3'])
        finally:sp._scope.reset(token);rr._retry.reset(t)
    def test_arithmetic(self):
        def q(stem,opts):return {'question':stem,'question_type':'single_choice','options':dict(zip('ABCD',opts))}
        cases=[(q('Một khung dài 64 bit truyền ở tốc độ 2 Mbit/s. Thời gian truyền khung là bao nhiêu?', ['32 μs','16 μs','64 μs','4 μs']),'A'),(q('Trong phương pháp CRC, G = 1011, I = 1011, P = 1011000. Chia XOR, phần dư là bao nhiêu?', ['001','000','010','111']),'B'),(q('Bức điện gồm: 2 bit đầu, 2 byte dữ liệu và 4 bit kiểm tra. Tổng số bit của bức điện là bao nhiêu?', ['18 bit','20 bit','22 bit','24 bit']),'C'),(q('Đường dây dài l = 200 m (tốc độ lan truyền 200.000.000 m/s). T_B >= 5 · T_S. Tốc độ truyền tối đa là bao nhiêu?', ['100 kbit/s','200 kbit/s','300 kbit/s','400 kbit/s']),'B')]
        for x,a in cases:self.assertEqual(calc.candidate(x).get('answer'),a,calc.candidate(x))
        bad=cases[0][0].copy();bad['question']=bad['question'].replace('64 bit','64 bit (2 byte)');self.assertNotEqual(calc.candidate(bad)['status'],'solved')
        bad=cases[1][0].copy();bad['question']=bad['question'].replace('1011000','1011001');self.assertNotEqual(calc.candidate(bad)['status'],'solved')
    def test_all_records(self):
        # Optional external dataset; no data in release stage.
        import os
        p=os.environ.get('AI4I_TEST_BANK')
        if not p:self.skipTest('External bank not supplied')
        rows=[json.loads(l) for l in Path(p).read_text().splitlines()]
        for r in rows:
            q,p=sp.engine_probe(r['raw']);self.assertEqual(q['question_type'],r['question_type']);self.assertEqual(q['options'],r['options']);self.assertIsNone(p['validation_error'])
        self.assertEqual(len(rows),600)
if __name__=='__main__':unittest.main()
