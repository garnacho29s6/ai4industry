import json,unittest,statistics,time
from pathlib import Path
from unittest.mock import patch
from fullbook.bridge import blocks
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.adaptive_semantic import run,parse_intent,plans_for,context_for,safe_hint,ground
from sample_parser import split_sample
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
E=Engine();CASES=json.loads((Path(__file__).parent/'v282_semantic_cases.json').read_text())
def fake(prompt,labels):
    # Simulation ONLY. Never used by runtime. This validates the finite-choice path.
    # Choose by linguistic interpretation only; not exam-answer truth.
    winner='B' if 'phía phát' in prompt else 'A'
    return ({x:.94 if x==winner else .06/(len(labels)-1) for x in labels},.9,100)
def forbidden(*args):raise AssertionError('unexpected neural call')
class Adaptive(unittest.TestCase):
 def test_source_led_cpu(self):
    rows=[c for c in CASES if c['expected_selection']=='cpu'];lat=[]
    for c in rows:
        r=run(c['raw'],B,engine=E,select=forbidden);self.assertEqual(r['candidate'],c['answer'],(c['id'],r));self.assertEqual(r['selection'],'unique_cpu');self.assertEqual(r['model_calls'],0);self.assertFalse(r['automatic_answer_allowed']);lat.append(r['latency_ms'])
    print('V228_CPU_SOURCE_LED',json.dumps({'cases':len(rows),'p50_ms':statistics.median(lat),'scope':'source-led natural wording with explicit contexts; not independent holdout'}))
 def test_simulated_neural(self):
    rows=[c for c in CASES if c['expected_selection']=='neural']
    for c in rows:
        r=run(c['raw'],B,engine=E,select=fake);self.assertEqual(r['candidate'],c['answer'],(c['id'],r));self.assertEqual(r['selection'],'neural_id');self.assertEqual(r['model_calls'],1);self.assertFalse(r['automatic_answer_allowed'])
    print('V228_NEURAL_SIMULATION',len(rows))
 def test_rejects(self):
    for c in CASES:
        if c['expected_selection']=='abstain':
            r=run(c['raw'],B,engine=E,select=forbidden);self.assertIsNone(r['candidate'],(c['id'],r))
 def test_neural_reject_uncertain(self):
    c=next(c for c in CASES if c['expected_selection']=='neural')
    for score in [lambda p,l:({x:1/len(l) for x in l},.9,100),lambda p,l:({x:.98 if x==l[-1] else .02/(len(l)-1) for x in l},.9,100),lambda p,l:({x:.98 if x==l[0] else .02/(len(l)-1) for x in l},.01,100),lambda p,l:({x:float('nan') for x in l},.9,100),lambda p,l:({'Z':1.0},.9,100)]:
        r=run(c['raw'],B,engine=E,select=score);self.assertIsNone(r['candidate']);self.assertFalse(r['automatic_answer_allowed'])
 def test_neural_required_for_paraphrase(self):
    for c in CASES:
        if c['expected_selection']=='neural':self.assertIsNone(run(c['raw'],B,engine=E)['candidate'])
        if c['id'].startswith('dev28-n'):self.assertEqual(run(c['raw'],B,engine=E,select=forbidden)['candidate'],c['answer'])
 def test_source_binding(self):
    c=CASES[0];r=run(c['raw'],{'matched_blocks':set()},engine=E,select=forbidden);self.assertIsNone(r['candidate'])
 def test_option_permutation_and_polarity(self):
    for c in [x for x in CASES if x['expected_selection']=='cpu']:
        _,stem,opts=split_sample(c['raw']);header='Câu 1. (Chọn 1 đáp án)\n'
        raw=header+stem+'\nA. '+opts['B']+'\nB. '+opts['A'];r=run(raw,B,engine=E,select=forbidden);self.assertEqual(r['candidate'],'A' if c['answer']=='B' else 'B',c['id'])
 def test_scope_rate_not_substring(self):
    c=next(c for c in CASES if c['id']=='dev28-s08')
    # 1500 kbit/s has distinct scoped record. Use provable bound for that record.
    x=c['raw'].replace('500 kbit/s','1500 kbit/s').replace('400 m','200 m')
    r=run(x,B,engine=E,select=forbidden);self.assertEqual(r['candidate'],'A')
    for plans in r['plans'].values():self.assertTrue(all(p['scope'].endswith('1500 kbit/s') for p in plans))
 def test_no_plan_for_hidden_condition(self):
    c=CASES[0]
    for x in ['Độ rộng định danh khi có lỗi','Không phải độ rộng định danh','Độ rộng định danh hoặc CRC']:
        r=run(c['raw'].replace('Độ rộng định danh',x),B,engine=E,select=forbidden);self.assertIsNone(r['candidate'])
 def test_reader_offsets(self):
    txt='Giá trị là 200 mV. Điều kiện khác.'
    hint={'source':'x','start':0,'end':18,'text':txt[:18],'null_margin':2.0}
    self.assertTrue(safe_hint(hint,'x',txt))
    for h in [{**hint,'start':1,'text':txt[1:18]},{**hint,'null_margin':float('nan')},{**hint,'text':'200 V'},{**hint,'source':'y'}]:self.assertFalse(safe_hint(h,'x',txt))
 def test_reader_does_not_authorize(self):
    class Reader:
        def score(self,q,ctx):
            return [{'start':0,'end':min(10,len(s)),'span':s[:10],'null_margin':3.0} for s in ctx]
    c=next(c for c in CASES if c['id']=='dev28-r02')
    r=run(c['raw'],B,engine=E,select=forbidden,reader=Reader());self.assertIsNone(r['candidate']);self.assertFalse(r['automatic_answer_allowed']);self.assertLessEqual(r['reader_calls'],2)
 def test_budget(self):
    r=run(CASES[0]['raw'],B,engine=E,select=forbidden,budget_s=0);self.assertIsNone(r['candidate'])
 def test_default_off_contract(self):
    s=(Path(__file__).resolve().parent.parent/'image_app/service.py').read_text() if (Path(__file__).resolve().parent.parent/'image_app/service.py').is_file() else ''
    if s:self.assertIn("AI4I_V228_SHADOW','off'",s)
if __name__=='__main__':unittest.main(verbosity=2)
