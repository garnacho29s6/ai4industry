import unittest
from fractions import Fraction as F
from fullbook.compiler import contract as c
from fullbook.compiler.constraints import State

def call(pid,values,extra=(),remove=(),budget=200):
 p=c.records('graph_plans')[pid];cs={k:State.PASS for k in [*p['conditions'],*extra]}
 for n in p['nodes']:
  if n['formula_id']:cs.update({k:State.PASS for k in c.records('formulas')[n['formula_id']]['constraint_ids']})
 for k in remove:cs.pop(k,None)
 inp={k:c.BoundValue(value=str(x),kind=p['external_slots'][k]['quantity_kind'],unit='s' if k in ('validated_worst_case_response','deadline') else 'mm²' if k=='cable_cross_section' else p['external_slots'][k]['unit'],scope='synthetic',evidence='typed fixture') for k,x in values.items()}
 return c.execute_plan(pid,inp,cs,'synthetic',budget_ms=budget)
class Graphs(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from fullbook.compiler.runtime import warmup
  warmup()
 def test_deadline(self):
  values=dict(stations=4,request_time=F(1,1000),response_time=F(2,1000),other_per_station=0,fixed_time=0,validated_worst_case_response=F(5,1000),deadline=F(6,1000));extra=('worst_case_response_independently_validated','same_deadline_scope')
  r=call('bus_polling_deadline',values,extra)['outputs']['n2'];self.assertEqual(F(r['cycle_seconds']),F(12,1000));self.assertEqual(r['deadline_status'],'PASS');self.assertFalse(r['cycle_used_as_worst_case'])
  r=call('bus_polling_deadline',{**values,'deadline':F(4,1000)},extra)['outputs']['n2'];self.assertEqual(r['deadline_status'],'FAIL')
  with self.assertRaises(ValueError):call('bus_polling_deadline',values,extra,remove=(extra[0],))
 def test_mbp(self):
  vals=dict(stations=6,per_station=F(10,1000),reserve=F(9,1000),table_id='table_b00640',supply_type='Kiểu IV',current_limit_column=4,cable_cross_section=F(4,5));extra=('mbp_safety_verified','mbp_power_verified','mbp_device_count_verified','mbp_reserve_verified')
  r=call('mbp_power_and_length',vals,extra)['outputs']['n2'];self.assertEqual(r['current_A'],'69/1000');self.assertEqual(r['maximum_length_m'],'1900')
  r=call('mbp_power_and_length',{**vals,'current_limit_column':5},extra)['outputs']['n2'];self.assertEqual(r['maximum_length_m'],'1300')
  r=call('mbp_power_and_length',{**vals,'stations':20},extra)['outputs']['n2'];self.assertEqual(r['current_status'],'FAIL');self.assertIsNone(r['maximum_length_m'])
  for change in ({'supply_type':'Kiểu I'},{'reserve':0},{'cable_cross_section':1},{'table_id':'other'}):
   with self.subTest(change=change),self.assertRaises(ValueError):call('mbp_power_and_length',{**vals,**change},extra)
  with self.assertRaises(ValueError):call('mbp_power_and_length',vals,extra,remove=(extra[0],))
if __name__=='__main__':unittest.main(verbosity=2)
