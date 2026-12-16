import unittest,json,math
from fractions import Fraction as F
from fullbook.compiler import contract as c
from fullbook.compiler.constraints import State

def conditions(fid):return {k:State.PASS for k in c.records('formulas')[fid]['constraint_ids']}
def ev(fid,args):return c.evaluate(fid,args,conditions(fid),'fixture')
class Contract(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from fullbook.compiler.runtime import warmup
  warmup()
 def test_schema(self):
  import jsonschema
  self.assertEqual(c.verify()['formulas'],82)
  for s in (c.P/'schemas').glob('*.schema.json'):
   d=c.P/s.name.replace('.schema','');jsonschema.validate(json.loads(d.read_text()),json.loads(s.read_text()))
 def test_typed(self):
  self.assertEqual(ev('frame_time',{'payload':[19,'byte'],'overhead':[11,'byte'],'rate':[400,'kbit/s']})['exact_fraction'],'3/5000')
  self.assertEqual(c.inverse('frame_time','rate',{'payload':[19,'byte'],'overhead':[11,'byte']},F(3,5000),conditions('frame_time'),'fixture'),[400000,'bit/s'])
  for values,cs in [({'payload':[19,'byte'],'overhead':[11,'byte'],'rate':[400,'kbit/s']},{}),({'payload':[19,'byte'],'overhead':[11,'byte'],'rate':[400,'kbaud']},conditions('frame_time'))]:
   with self.assertRaises(ValueError):c.evaluate('frame_time',values,cs,'fixture')
  with self.assertRaises(ValueError):ev('optical_critical_printed',{})
 def test_constraints(self):
  f=c.check_constraint
  self.assertEqual(f("rs422_vcm","RS-422 receiver",[5,"V"],{"receiver_common_mode":True})["status"],"PASS")
  self.assertEqual(f("rs422_vcm","RS-422 receiver",[9,"V"],{"receiver_common_mode":True})["status"],"FAIL")
  self.assertEqual(f("rs422_vcm","RS-422 receiver",[9,"V"],{})["status"],"UNKNOWN")
  self.assertEqual(f("rs422_vcm","wrong scope",[5,"V"],{"receiver_common_mode":True})["status"],"UNKNOWN")
 def test_graphs(self):
  examples={
   'frame_plus_propagation':({'payload':320,'overhead':80,'rate':100000,'length':200,'speed':200000000,'other_delay':F(3,1000000)}, {'n3':F(1001,250000)}),
   'dielectric_propagation':({'epsilon':4,'length':300},{'n1':F(1,2),'n2':F(1,500000)}),
   'snr_db_capacity':({'snr_db':0,'bandwidth':5000},{'n2':5000}),
   'modbus_rtu_wire_time':({'data_bytes':6,'start':1,'data':8,'parity':1,'stop':1,'explicit_zero_overhead':0,'rate':11000},{'n4':F(1,100),'n5':F(7,2000)}),
   'interbus_wire_time':({'payload_bytes':8,'explicit_zero_overhead':0,'rate':1000000},{'n3':F(182,1000000)}),
   'ethernet_wire_time':({'payload_bytes':20,'explicit_preamble_or_zero':64,'rate':10000000},{'n2':F(576,10000000)})}
  for pid,(v,want) in examples.items():
   with self.subTest(plan=pid):
    p=c.records('graph_plans')[pid];cs={k:State.PASS for k in p['conditions']};cs.update({k:State.PASS for k in ('byte_count_to_bits','bit_count_to_bits','bytes_and_uart_bits')})
    for n in p['nodes']:
     if n['formula_id']:cs.update(conditions(n['formula_id']))
    inp={k:c.BoundValue(value=str(x),kind=p['external_slots'][k]['quantity_kind'],unit=p['external_slots'][k]['unit'],scope='fixture',evidence='synthetic test') for k,x in v.items()}
    r=c.execute_plan(pid,inp,cs,'fixture',budget_ms=200)
    if want:
     for n,x in want.items():self.assertEqual(F(r['outputs'][n]['value']),F(x))
    else:self.assertEqual(set(r['outputs']),set(p['output_nodes']))
    self.assertFalse(r['automatic_answer_allowed'])
    with self.assertRaises(ValueError):c.execute_plan(pid,inp,{},'fixture')
    bad=dict(inp);k=next(iter(bad));bad[k]=bad[k].model_copy(update={'scope':'other'})
    with self.assertRaises(ValueError):c.execute_plan(pid,bad,cs,'fixture')
if __name__=='__main__':unittest.main(verbosity=2)
