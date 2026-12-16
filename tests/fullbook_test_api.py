import unittest
from knowledge_api import table_cell,fact_evidence,diagram_evidence
class Tests(unittest.TestCase):
 def test_cell_coordinates_and_conditions(self):
  c=table_cell('table_b00876',1,3)
  self.assertEqual(c['raw_value'],'400');self.assertIn('500',c['column_header']);self.assertFalse(c['automatic_answer_allowed'])
 def test_repeated_headers(self):
  a=table_cell('table_b00640',3,4);b=table_cell('table_b00640',3,5)
  self.assertEqual(a['column_header'],b['column_header']);self.assertNotEqual(a['raw_value'],b['raw_value'])
 def test_invalid_lookup(self):
  for args in [('missing',0,0),('table_b00640',-1,0),('table_b00640',0,99)]:
   with self.assertRaises(ValueError):table_cell(*args)
 def test_fact_and_asset(self):
  f=fact_evidence('RS-485','segment load limit');self.assertEqual(len(f),1);self.assertEqual(f[0]['value'],32)
  self.assertEqual(fact_evidence('unknown','unknown'),[])
  self.assertEqual(diagram_evidence('fig_3_11')['source']['pdf_pages'],[129])
