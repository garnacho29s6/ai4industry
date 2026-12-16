import os,unittest,types,contextlib,io,copy
from unittest.mock import patch
from service import Service

class Isolation(unittest.TestCase):
 def test_off_shadow_failure(self):
  from fullbook.compiler.runtime import warmup
  warmup()
  ai=types.SimpleNamespace(**{k:object() for k in ('model','encoder','builder','indexes','emb','processor')})
  expected={'valid':True,'answer':'B','canonical_answer':'B','route':'R1','method':'primary'}
  raw='Câu 1. (Chọn 1 đáp án)\nTốc độ bit 200 kbit/s. Tính chu kỳ bit?\nA. 5 μs\nB. 2 μs\nC. 8 μs\nD. 10 μs'
  with patch.dict(os.environ,{'AI4I_FULLBOOK_MODE':'off','AI4I_V226_MODE':'off'}):
   svc=Service(ai)
   with patch('sample_parser.checked_predict',return_value=expected) as predict:
    a=svc.solve(raw);svc.v226_ready=True
    with patch.dict(os.environ,{'AI4I_V226_MODE':'shadow'}):
     with contextlib.redirect_stdout(io.StringIO()) as logs:b=svc.solve(raw)
     self.assertIn('V226_SHADOW',logs.getvalue());self.assertIn('"answer": "A"',logs.getvalue())
     with patch('fullbook.compiler.runtime.from_raw',side_effect=RuntimeError('injected')):
      with contextlib.redirect_stdout(io.StringIO()) as logs:c=svc.solve(raw)
     self.assertIn('V226_SHADOW_ERROR',logs.getvalue());self.assertEqual(predict.call_count,3)
  for x in (a,b,c):x.pop('seconds')
  self.assertEqual(a,b);self.assertEqual(a,c);self.assertEqual(expected['answer'],'B')
if __name__=='__main__':unittest.main(verbosity=2)
