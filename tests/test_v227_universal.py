import unittest,json,statistics,os
from fractions import Fraction as F
from unittest.mock import patch
from fullbook.bridge import blocks
from fullbook.compiler.constraints import State
from fullbook.compiler.universal_ir import Quantity,NumericClaim,EdgeClaim,TableClaim,Logic
from fullbook.compiler.universal_knowledge import knowledge,mine_paragraphs,eligible,Record,Knowledge
from fullbook.compiler.universal_reasoner import Engine,numeric_eval
BIND={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
K=knowledge();E=Engine(K)
def conditions(r):return {**{c:State.PASS for c in r.conditions},**{c:State.FAIL for c in r.exceptions}}
def qtext(r,op,val):return NumericClaim(r.entity,r.attribute,r.scope,op,Quantity.read(val,r.quantity[0].semantic if r.relation=='range' else r.quantity.semantic))
def rec(id):return K.rows['facts',id]
class TestUniversal(unittest.TestCase):
 def test_inventory(self):
  counts=K.inventory()['counts'];self.assertGreaterEqual(counts['facts'],213);self.assertGreaterEqual(counts['relationships'],140);self.assertGreaterEqual(counts['table_cells'],1660);self.assertGreaterEqual(counts['constraints'],319);self.assertEqual(K.inventory()['automatic_authorized'],0)
  self.assertTrue(all(not r.automatic_answer_allowed for r in K.rows.values()));self.assertGreater(K.graph.number_of_edges(),100)
 def test_mining(self):
  hits=mine_paragraphs();self.assertGreater(len(hits),10)
  for h in hits:self.assertFalse(h['automatic_answer_allowed']);self.assertEqual(blocks()[h['block_id']]['text'][h['start']:h['end']],h['quote']);self.assertEqual(h['review_status'],'unreviewed_candidate')
 def test_units(self):
  self.assertEqual(Quantity.read('200 mV','voltage'),Quantity.read('0,2 V','voltage'))
  for text,dim in [('200 V','current'),('10 baud','bandwidth'),('20 MB/s','bit_rate')]:
   with self.assertRaises(ValueError):Quantity.read(text,dim)
 def test_typed_cross_protocol(self):
  # Source-led typed caller fixtures, not evaluation questions or automatic scope proof.
  checked=0;entities=set()
  for r in K.rows.values():
   if r.kind!='facts' or r.quantity is None or not eligible(r,BIND):continue
   if len(K.properties[(r.entity,r.attribute,r.scope)])!=1:continue
   q=NumericClaim(r.entity,r.attribute,r.scope,r.relation,r.quantity)
   a=E.evaluate(q,BIND,conditions(r));self.assertEqual(a['state'],'PASS',(r.id,a));self.assertFalse(a['automatic_answer_allowed']);checked+=1;entities.add(r.entity)
  self.assertGreaterEqual(checked,20);self.assertGreaterEqual(len(entities),6)
  print('V227_TYPED_SWEEP',json.dumps({'records':checked,'entities':sorted(entities),'scope':'caller-supplied conditions; source-led fixtures only'}))
 def test_condition_and_scope(self):
  r=rec('constraint_fact_can_id_standard');q=qtext(r,'eq','11 bit')
  self.assertEqual(E.evaluate(q,BIND,conditions(r))['state'],'PASS');self.assertEqual(E.evaluate(q,BIND)['state'],'UNKNOWN');self.assertEqual(E.evaluate(q,{'matched_blocks':set(),'matched_assets':set()},conditions(r))['state'],'UNKNOWN')
  self.assertEqual(E.evaluate(NumericClaim(q.entity,q.attribute,'wrong',q.relation,q.value),BIND,conditions(r))['state'],'UNKNOWN')
  self.assertEqual(E.evaluate(qtext(r,'eq','29 bit'),BIND,conditions(r))['state'],'FAIL')
 def test_range_no_exact_extremum(self):
  r=rec('constraint_fact_rs485_vcm');c=conditions(r)
  for op,val,state in [('le','12 V','PASS'),('le','15 V','PASS'),('ge','15 V','FAIL'),('le','7 V','UNKNOWN'),('maximum','12 V','UNKNOWN'),('eq','0 V','UNKNOWN'),('witness','0 V','UNKNOWN')]:self.assertEqual(E.evaluate(qtext(r,op,val),BIND,c)['state'],state,(op,val))
 def test_edge_open_world(self):
  r=next(r for r in K.rows.values() if r.kind=='relationships' and eligible(r,BIND) and type(r.raw['object']) is str)
  q=EdgeClaim(r.entity,r.attribute,r.raw['object'],r.scope);c=conditions(r)
  self.assertEqual(E.evaluate(q,BIND,c)['state'],'PASS');self.assertEqual(E.evaluate(Logic('not',(q,)),BIND,c)['state'],'FAIL');self.assertEqual(E.evaluate(Logic('not',(EdgeClaim(r.entity,r.attribute,'unknown object',r.scope),)),BIND,c)['state'],'UNKNOWN')
 def test_table(self):
  r=next(r for r in K.rows.values() if r.kind=='table_cells' and eligible(r,BIND) and r.raw.get('header') and type(r.raw.get('header'))is str and all(type(x)is str for x in r.raw.get('row_context',[])))
  x=r.raw;q=TableClaim(x['table_id'],x['row'],x['column'],x['header'],tuple(x['row_context']),x['value'])
  self.assertEqual(E.evaluate(q,BIND,conditions(r))['state'],'PASS');self.assertEqual(E.evaluate(TableClaim(q.table_id,q.row,q.column,'wrong',q.row_context,q.value),BIND,conditions(r))['state'],'UNKNOWN')
 def test_compiler_data_driven(self):
  r=rec('constraint_fact_can_id_standard');raw='Câu 1. (Chọn 1 đáp án)\nTheo giáo trình, những nhận định nào ĐÚNG về CAN?\nA. Độ dài định danh là 11 bit\nB. Độ dài định danh là 29 bit'
  a=E.audit(raw,BIND,r.scope,conditions(r));self.assertEqual(a['candidate'],'A',a);self.assertFalse(a['automatic_answer_allowed']);self.assertIsNone(E.audit(raw,BIND)['candidate']);self.assertIsNone(E.audit(raw.replace('11 bit','11 bit hoặc 29 bit'),BIND,r.scope,conditions(r))['candidate']);self.assertEqual(E.audit(raw.replace('ĐÚNG','SAI'),BIND,r.scope,conditions(r))['candidate'],'B')
 def test_logic(self):
  r=rec('constraint_fact_can_id_standard');a=qtext(r,'eq','11 bit');b=qtext(r,'eq','29 bit');c=conditions(r)
  self.assertEqual(E.evaluate(Logic('and',(a,b)),BIND,c)['state'],'FAIL');self.assertEqual(E.evaluate(Logic('or',(a,b)),BIND,c)['state'],'PASS')
  self.assertEqual(E.evaluate(Logic('not',(a,)),BIND)['state'],'UNKNOWN')
 def test_conflict(self):
  r=rec('constraint_fact_can_id_standard');from dataclasses import replace
  b=replace(r,id='synthetic_conflict',quantity=Quantity.read('29 bit','information'))
  with patch('fullbook.compiler.universal_reasoner.eligible',return_value=True):self.assertEqual(Engine(Knowledge([r,b])).evaluate(qtext(r,'eq','11 bit'),BIND,conditions(r))['state'],'UNKNOWN')
 def test_budget(self):
  r=rec('constraint_fact_can_id_standard');self.assertEqual(E.evaluate(qtext(r,'eq','11 bit'),BIND,conditions(r),deadline=0)['state'],'UNKNOWN')
 def test_shadow_no_change(self):
  import types
  from fullbook.compiler.universal_shadow import install
  old={'status':'unsupported'};m=types.SimpleNamespace(candidate=lambda q,**kw:old)
  with patch.dict(os.environ,{'AI4I_V227_SHADOW':'on'}):install(m);self.assertIs(m.candidate({'description':'figure'}),old);self.assertIs(m.candidate({}),old)
 def test_smt_when_available(self):
  import importlib.util
  if importlib.util.find_spec('z3') is None:self.skipTest('z3 runtime not installed')
  # Cold import and solver initialization are not request latency. Keep the
  # production 100 ms deadline and fail-closed behavior; use a separate
  # functional QA budget for the real SMT checks.
  import time,z3
  from fullbook.compiler.constraints import entail
  start=time.monotonic()
  warm=z3.SolverFor('QF_LRA');warm.set(timeout=1000)
  x=z3.Real('v227_warmup');warm.add(x==11)
  self.assertEqual(warm.check(),z3.sat)
  warm.push();warm.add(x!=11);self.assertEqual(warm.check(),z3.unsat);warm.pop()
  print('V227_SMT_WARMUP',json.dumps({'ms':round((time.monotonic()-start)*1000,3),'version':z3.get_version_string()}),flush=True)
  r=rec('constraint_fact_can_id_standard');c=conditions(r)
  for op,val,expected in [('eq','11 bit','PASS'),('eq','29 bit','FAIL'),('ne','11 bit','FAIL')]:
   q=qtext(r,op,val);t=time.monotonic();a=E.evaluate(q,BIND,c,deadline=t+.5,with_z3=True)
   print('V227_SMT_CHECK',json.dumps({'op':op,'value':val,'state':a['state'],'reason':a['reason'],'ms':round((time.monotonic()-t)*1000,3)}),flush=True)
   self.assertEqual(a['state'],expected,a)
  self.assertEqual(entail([('x','gt',5),('x','lt',4)],('x','eq',11)),State.UNKNOWN)
  self.assertEqual(entail([('x','gt',0)],('x','gt',4)),State.UNKNOWN)
  q=qtext(r,'eq','11 bit');self.assertEqual(E.evaluate(q,BIND,c,deadline=0,with_z3=True)['state'],'UNKNOWN')
  t=time.monotonic();a=E.evaluate(q,BIND,c,with_z3=True)
  print('V227_SMT_DEFAULT_BUDGET',json.dumps({'state':a['state'],'reason':a['reason'],'ms':round((time.monotonic()-t)*1000,3)}),flush=True)
  self.assertIn(a['state'],('PASS','UNKNOWN'),a)
if __name__=='__main__':unittest.main(verbosity=2)
