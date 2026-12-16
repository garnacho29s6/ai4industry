"""Verify reviewed operations are reachable through the explicit typed diagnostic route.
Expected values are from independent handoff tests, not model answers. No benchmark/holdout.
"""
import json,unittest,math,copy
from decimal import Decimal
from pathlib import Path
from fullbook.typed_routes import probe
from fullbook import bridge
P=Path(__file__).parent

def textval(v,dim):
    if dim=='bool':return str(v).lower()
    if dim=='bytes':return ' '.join(f'{b:02X}' for b in v)
    if dim=='rows':return ' / '.join(v)
    if dim in ('int','bit_string'):return str(v)
    n,u=v; s=format(Decimal(str(n)),'f')
    # Explicit decimal avoids 1,234-like ambiguity in the existing parser.
    if '.' in s and len(s.split('.')[1])==3:s+='0'
    if '.' in s and len(s.split('.')[1])>8:s=str(Decimal(str(n))).replace('E','e')
    return s+' '+u

def query(fid,inputs):
    r=bridge.record_evidence('formula',fid)
    items='; '.join(f'{k} = {textval(v,r["inputs"][k])}' for k,v in inputs.items())
    return {'question':f'Theo mã công thức {fid}, '+(items+'. ' if items else '')+f'Tính {fid}?','question_type':'single_choice','options':{'A':'1','B':'2'}}

class Reviewed(unittest.TestCase):
    def test_all_reference_routes(self):
        cases=json.loads((P/'fullbook_coverage_tests.json').read_text())['valid_cases']; ids=set()
        for case in cases:
            fid=case['formula_id'];ids.add(fid)
            with self.subTest(fid=fid,inputs=case['inputs']):
                q=query(fid,case['inputs']); got=probe(q);self.assertIsNotNone(got)
                self.assertEqual(got['route_kind'],'explicit_registry_id');self.assertFalse(got['automatic_answer_allowed']);self.assertFalse(got['conditions_independently_verified'])
                want=case['expected'];val=got['result']
                if type(want) is float:self.assertTrue(math.isclose(val,want,rel_tol=1e-10,abs_tol=1e-30),(want,val))
                else:self.assertEqual(val,want)
                self.assertEqual(probe({**q,'options':{'A':'999','B':'-1'}}),got)
        self.assertEqual(len(ids),82);print('REVIEWED_EXPLICIT_ROUTES',len(cases),len(ids))
    def test_guards(self):
        q=query('optical_critical_printed',{'n1':[1.5,'1'],'n2':[1.2,'1'],'acknowledge_printed_conflict':False})
        with self.assertRaises(ValueError):probe(q)
        for stem in ['Theo mã công thức bit_time, rate = 1 Mbit/s; rate = 2 Mbit/s. Tính bit_time?', 'Theo mã công thức frame_time, payload = 1 byte. Tính frame_time?', 'Theo mã công thức can_crc_polynomial, x = 1. Tính can_crc_polynomial?']:
            with self.assertRaises(ValueError):probe({'question':stem,'question_type':'single_choice'})
        self.assertIsNone(probe({'question':'Theo mã công thức bit_time, rate = 1 Mbit/s. Tính nyquist?','question_type':'single_choice'}))
        self.assertIsNone(probe({'question':'Theo mã công thức unknown, Tính unknown?','question_type':'single_choice'}))
        self.assertIsNone(probe({**q,'question_type':'multi_answer'}))
    def test_cell_review_contract(self):
        from fullbook.knowledge_api import table_cell
        a=table_cell('table_b01139',4,2);self.assertEqual(a['status'],'printed_conflict');self.assertFalse(a['automatic_answer_allowed'])
        self.assertIn('independent_comparison',a);self.assertIn('review_notes',a)
        a['source'].clear();self.assertTrue(table_cell('table_b01139',4,2)['source'])
if __name__=='__main__':unittest.main(verbosity=2)
