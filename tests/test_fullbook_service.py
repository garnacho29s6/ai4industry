import unittest,os,types,copy,contextlib,io
from unittest.mock import patch
from fullbook import bridge
from service import Service
class Tests(unittest.TestCase):
 def test_shadow_does_not_mutate_response(self):
  ai=types.SimpleNamespace(**{k:object() for k in ('model','encoder','builder','indexes','emb','processor')})
  r={'valid':True,'answer':'B','canonical_answer':'B','route':'CALC','method':'primary','v29':{'status':'unsupported'}}
  raw='Câu 1. (Chọn 1 đáp án)\nTheo parity chẵn, dữ liệu = 0101. Tính bit parity?\nA. 0\nB. 1'
  binding={'matched_blocks':frozenset(),'matched_assets':frozenset()}
  with patch.dict(os.environ,{'AI4I_FULLBOOK_MODE':'off'}):svc=Service(ai)
  with patch('sample_parser.checked_predict',return_value=r) as fn:
   off=svc.solve(raw);svc.fullbook_binding=binding
   with contextlib.redirect_stdout(io.StringIO()) as logs:on=svc.solve(raw)
   self.assertIn('FULLBOOK_SHADOW',logs.getvalue());self.assertIn('parity_even',logs.getvalue())
   with patch('fullbook.bridge.shadow',side_effect=RuntimeError('injected')):
    with contextlib.redirect_stdout(io.StringIO()) as logs:failed=svc.solve(raw)
   self.assertIn('FULLBOOK_SHADOW_ERROR',logs.getvalue());self.assertEqual(fn.call_count,3)
  for x in (off,on,failed):x.pop('seconds')
  self.assertEqual(off,on);self.assertEqual(off,failed);self.assertEqual(r['answer'],'B')
if __name__=='__main__':unittest.main(verbosity=2)
