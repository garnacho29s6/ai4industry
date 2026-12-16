import json,math,time,unittest
from pathlib import Path
from linker import evaluate,lexical,rank,cards_for
from metrics import summarize
from fullbook.bridge import blocks
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.adaptive_semantic import run
ROOT=Path(__file__).parent
OLD=ROOT/'old_cases.json' if (ROOT/'old_cases.json').is_file() else ROOT.parent/'v282_semantic_cases.json'
CASES=json.loads(OLD.read_text())+json.loads((ROOT/'cases.json').read_text());C={c['id']:c for c in CASES}
E=Engine();B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
def never(*a):raise AssertionError('unexpected score call')
def mock(attr):
 def score(q,cards):
  assert not any(ch.isdigit() for s in [q,*cards] for ch in s)
  return [4. if s.split(';')[0]==attr else -4. for s in cards]
 return score
class Contracts(unittest.TestCase):
 def test_unchanged_cpu_and_grammar_abstentions(self):
  for c in CASES[:34]:
   if c['expected_selection']=='neural':continue
   r=evaluate(c['raw'],B,E,never,'bge');self.assertEqual(r['candidate'],c['answer'],(c['id'],r));self.assertEqual(r['model_calls'],0);self.assertFalse(r['automatic_answer_allowed']);self.assertNotIn('error',r)
 def test_frozen_new_and_old_oracle_links(self):
  for c in CASES:
   if not c.get('expected_attribute'):continue
   r=evaluate(c['raw'],B,E,mock(c['expected_attribute']),'bge');self.assertEqual(r['candidate'],c['answer'],(c['id'],r));self.assertEqual(r['model_calls'],1);self.assertFalse(r['automatic_answer_allowed']);self.assertTrue(all(x['attribute']==c['expected_attribute'] for x in r['selected_interpretation'].values()));self.assertTrue(all(r['selected_evidence_routes'].values()))
 def test_uncertainty_and_wrong_dimension(self):
  c=C['dev282-n03'];cards=cards_for(E,'RS-485')
  r=evaluate(c['raw'],B,E,lambda q,cs:[0.]*len(cs),'bge');self.assertIsNone(r['candidate']);self.assertEqual(r['reason'],'uncertain attribute or scope')
  r=evaluate(c['raw'],B,E,mock('Trở kháng đầu vào'),'bge');self.assertIsNone(r['candidate']);self.assertEqual(r['reason'],'uncertain attribute or scope')
  self.assertIsNone(rank('điện áp',cards,{'common mode voltage'},lambda q,c:[-5.]*len(c),'bge')['accepted'])
 def test_mean_pool(self):
  import torch
  from models import mean_pool
  h=torch.tensor([[[3.,0.],[0.,4.],[999.,999.]],[[3.,4.],[123.,123.],[0.,0.]]],dtype=torch.float16)
  emb=mean_pool(h,torch.tensor([[1,1,0],[1,0,0]]))
  self.assertTrue(torch.allclose(emb,torch.tensor([[.6,.8],[.6,.8]]),atol=1e-6))
 def test_bad_scores(self):
  for f in [lambda q,c:[math.nan]*len(c),lambda q,c:[1.],lambda q,c:[True]*len(c),lambda q,c:[math.inf]*len(c)]:
   r=evaluate(C['dev282-n01']['raw'],B,E,f,'bge');self.assertIsNone(r['candidate']);self.assertIn('error',r)
  r=evaluate(C['dev282-n01']['raw'],B,E,lambda q,c:[2.]*len(c),'e5');self.assertIsNone(r['candidate']);self.assertIn('error',r)
 def test_missing_source_and_deadline(self):
  c=C['dev282-n01'];r=evaluate(c['raw'],{'matched_blocks':set()},E,never,'bge');self.assertIsNone(r['candidate']);self.assertEqual(r['model_calls'],0)
  r=evaluate(c['raw'],B,E,never,'bge',budget_s=0);self.assertIsNone(r['candidate']);self.assertEqual(r['model_calls'],0)
 def test_negative_score_diagnostics_not_hidden(self):
  c=C['dev29-r04'];r=evaluate(c['raw'],B,E,mock('common mode voltage'),'bge')
  # A bad semantic model may confidently select an incorrect link; proof cannot
  # repair wrong semantics. This is deliberately detected, not asserted impossible.
  self.assertEqual(r['candidate'],'A');self.assertFalse(r['automatic_answer_allowed'])
 def test_permutation_truth_blind(self):
  from sample_parser import split_sample
  for c in CASES:
   if not c.get('expected_attribute'):continue
   _,stem,opts=split_sample(c['raw']);calls=[]
   def f(q,cs):calls.append((q,cs));return mock(c['expected_attribute'])(q,cs)
   r=evaluate(c['raw'],B,E,f,'bge');s=stem.replace('ĐÚNG','SAI');rr=evaluate('Câu 1. (Chọn 1 đáp án)\n'+s+'\nA. '+opts['B']+'\nB. '+opts['A'],B,E,f,'bge');self.assertEqual(r['candidate'],rr['candidate']);self.assertEqual(calls[0],calls[1])
 def test_gate_rejects_false_link_even_when_answer_same(self):
  rows=[]
  for c in CASES:
   s=mock(c['expected_attribute']) if c.get('expected_attribute') else lambda q,cs:[-4.]*len(cs)
   r=evaluate(c['raw'],B,E,s,'bge');rows.append({'id':c['id'],'report':r})
  x=summarize(CASES,rows,'bge');self.assertTrue(x['quality_gate'],x)
  next(x for x in rows if x['id']=='dev282-n01')['report']['selected_interpretation']['A']['attribute']='wrong'
  self.assertFalse(summarize(CASES,rows,'bge')['quality_gate'])
  next(x for x in rows if x['id']=='dev29-r04')['report']['rankings']={'test':{'top':'wrong','accepted':'wrong','score':4.,'margin':2.}}
  self.assertIn('dev29-r04',summarize(CASES,rows,'bge')['negative_link_accepts'])
if __name__=='__main__':unittest.main(verbosity=2)
