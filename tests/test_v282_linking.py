"""Adversarial/source-led QA. No real Qwen or reader result asserted here."""
import hashlib,json,statistics,time,unittest
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
from fullbook.bridge import blocks
from fullbook.compiler.adaptive_semantic import run,plans_for,parse_intent,ground
from fullbook.compiler.semantic_linking import link_kind,canonical_property,selection_prompt
from fullbook.compiler.semantic_evidence import route
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.universal_knowledge import Knowledge
from fullbook.compiler.universal_ir import Quantity
from sample_parser import split_sample
C={c['id']:c for c in json.loads((Path(__file__).parent/'v282_semantic_cases.json').read_text())}
E=Engine();B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
def no(*args):raise AssertionError('neural must not be called')
def pick(w):return lambda p,l:({x:.94 if x==w else .06/(len(l)-1) for x in l},.9,99)
def per(c,engine=E):
 _,stem,opts=split_sample(c['raw']);e,_,frags=parse_intent(stem,engine.kb)
 return {k:plans_for(engine,e,v,frags) for k,v in opts.items()}
class Link(unittest.TestCase):
 def test_composition_and_no_loss(self):
  for p,a in [('kích thước định danh','độ rộng định danh'),('chiều dài định danh','độ dài định danh'),('mức điện áp đồng pha','điện áp chế độ chung'),('kích thước chiều dài cáp','chiều dài cáp'),('độ dài đoạn mạng','chiều dài đoạn mạng')]:self.assertEqual(link_kind(p,[a]),'compositional')
  for p,a in [('kích thước định danh mở rộng','độ rộng định danh'),('độ dài khung tối thiểu','độ dài khung'),('độ rộng CRC','độ rộng LRC'),('kích thước vỏ cáp','chiều dài cáp'),('kích thước cáp','chiều dài cáp'),('độ rộng đoạn mạng','chiều dài đoạn mạng'),('mức điện áp đầu ra đồng pha','điện áp đồng pha'),('trở kháng đầu vào','trở kháng đầu ra'),('điện áp vi sai','điện áp chế độ chung'),('độ dài trường dữ liệu','độ dài khung')]:self.assertIsNone(link_kind(p,[a]))
 def test_cpu_all_and_permutations(self):
  n=0;lat=[]
  for c in C.values():
   if c['expected_selection']!='cpu':continue
   _,stem,opts=split_sample(c['raw'])
   for sw in (False,True):
    for neg in (False,True):
     st=stem.replace('ĐÚNG','SAI') if neg and 'ĐÚNG' in stem else stem.replace('SAI','ĐÚNG') if neg else stem
     a,b=(opts['B'],opts['A']) if sw else (opts['A'],opts['B'])
     r=run('Câu 1. (Chọn 1 đáp án)\n'+st+'\nA. '+a+'\nB. '+b,B,engine=E,select=no)
     expected=c['answer'] if sw==neg else ('A' if c['answer']=='B' else 'B')
     self.assertEqual(r['candidate'],expected,(c['id'],r));self.assertEqual(r['selection'],'unique_cpu');self.assertEqual(r['model_calls'],0);self.assertFalse(r['automatic_answer_allowed']);n+=1;lat.append(r['latency_ms'])
  print('V282_CPU_PERMUTATIONS',json.dumps({'cases':n,'p50_ms':round(statistics.median(lat),3),'max_ms':max(lat)}))
 def test_negative_mutations(self):
  n=0
  for c in C.values():
   if c['expected_selection']!='cpu':continue
   _,stem,opts=split_sample(c['raw']);p=per(c)['A'][0].property_quote
   for m in ('Không phải '+p,p+' khi có lỗi',p+' hoặc CRC',p+' và CRC',p+' ngoại trừ trường hợp đặc biệt'):
    r=run('Câu 1. (Chọn 1 đáp án)\n'+stem+'\nA. '+opts['A'].replace(p,m,1)+'\nB. '+opts['B'].replace(p,m,1),B,engine=E,select=no)
    self.assertIsNone(r['candidate'],(c['id'],m,r));self.assertEqual(r['model_attempts'],0);n+=1
  print('V282_NEGATIVE_MUTATIONS',n)
 def test_neural_distinct_plans_and_truth_blind_prompt(self):
  for id,w in [('dev282-n01','B'),('dev282-n02','A'),('dev282-n03','A')]:
   c=C[id];prompts=[]
   def scorer(p,l):prompts.append((p,l));return pick(w)(p,l)
   r=run(c['raw'],B,engine=E,select=scorer);self.assertEqual(r['candidate'],c['answer'],r);self.assertGreaterEqual(r['plan_count'],c['min_plans']);self.assertEqual(r['model_calls'],1)
   self.assertTrue(all(v['attribute']==c['expected_attribute'] for v in r['selected_interpretation'].values()));self.assertFalse(r['automatic_answer_allowed'])
   for val in ('100 Ω','4 kΩ','12 V','15 V'):self.assertNotIn(val,prompts[0][0])
   self.assertIn('FINAL:',prompts[0][0]);self.assertEqual(prompts[0][1][-1],r['reject_label'])
   if c['min_plans']==2:self.assertNotEqual(run(c['raw'],B,engine=E,select=pick('A' if w=='B' else 'B'))['candidate'],c['answer'])
  r=run(C['dev282-r06']['raw'],B,engine=E,select=no);self.assertEqual(r['plan_count'],0);self.assertEqual(r['model_attempts'],0)
 def test_routing_source_binding_and_tables(self):
  for c in C.values():
   if not c.get('expected_source'):continue
   routes=route(E,per(c),B)
   for label,refs in routes.items():
    self.assertIn(c['expected_source'],[x['source'] for x in refs],(c['id'],label,refs))
    for x in refs:
     self.assertFalse(x['automatic_answer_allowed']);self.assertEqual(hashlib.sha256(blocks()[x['source']]['text'].encode()).hexdigest(),x['block_sha256'])
     if x['kind']=='table':self.assertFalse(x['reader_eligible']);self.assertEqual(x['table_text'],blocks()[x['source']]['text'])
   self.assertFalse(any(route(E,per(c),{'matched_blocks':set()}).values()))
  self.assertEqual(route(E,per(C['dev28-n03']),B)['A'][0]['source'],'b01371')
 def test_reader_only_bound_paragraph(self):
  c=C['dev282-n03'];sent=[]
  class Reader:
   def score(self,q,contexts):
    sent.extend(contexts);return [dict(start=s.index('Ngưỡng'),end=s.index('Ngưỡng')+6,span='Ngưỡng',null_margin=10.) for s in contexts]
  r=run(c['raw'],B,engine=E,select=pick('A'),reader=Reader());self.assertEqual(r['candidate'],'A');self.assertEqual(r['reader_calls'],2);self.assertTrue(sent);self.assertTrue(all(s==blocks()['b00584']['text'] for s in sent));self.assertTrue(all(x['source']=='b00584' for xs in r['reader']['hints'].values() for x in xs));self.assertEqual(r['reader']['table_routes']['A'][0]['source'],'b00586')
  r=run(C['dev282-n01']['raw'],B,engine=E,select=pick('B'),reader=Reader());self.assertEqual(r['reader_calls'],0);self.assertTrue(r['reader']['table_routes']['A']);self.assertFalse(r['automatic_answer_allowed'])
 def test_conflict_and_missing_context(self):
  c=C['dev28-n01'];r=E.kb.rows['facts','constraint_fact_can_id_standard'];bad=replace(r,id='synthetic_conflict',quantity=Quantity.read('29 bit','information'))
  e=Engine(Knowledge([r,bad]));self.assertIsNone(run(c['raw'],B,engine=e,select=no)['candidate'])
  self.assertIsNone(run(c['raw'],{'matched_blocks':set()},engine=E,select=no)['candidate'])
  self.assertIsNone(run(c['raw'],B,engine=E,select=no,budget_s=0)['candidate'])
 def test_score_validation(self):
  c=C['dev282-n03']
  for m,n in [(1.2,100),(.04,100),(.9,2049),(.9,True),(.9,0)]:
   r=run(c['raw'],B,engine=E,select=lambda p,l:({'A':.99,'B':.01},m,n));self.assertIsNone(r['candidate'],r)
if __name__=='__main__':unittest.main(verbosity=2)
