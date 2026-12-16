import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from service import Service,create_app
class Fake:
 def __init__(self):
  for k in ('model','encoder','builder','indexes','emb','processor'):setattr(self,k,object())
  self.calls=[]
 def predict_raw_with_trace(self,raw,**kw):
  self.calls.append((raw,kw));return {'valid':True,'answer':'A','image_assets':['test-asset'],'visual_tokens':128}
class Tests(unittest.TestCase):
 def setUp(self):
  # API-only fixture; parser integration is tested separately.
  self.patcher=patch("sample_parser.checked_predict",side_effect=lambda ai,raw,**kw: ai.predict_raw_with_trace(raw,**kw))
  self.patcher.start();self.addCleanup(self.patcher.stop)
  self.ai=Fake();self.client=TestClient(create_app(Service(self.ai)))
 def test_text_unchanged(self):
  raw='Câu 4. (Chọn 1 đáp án)\nMột tuyến cáp (ε = 2,3)\nqua dây.\nA. 3 us\nB. 2 μs\nC. 1 uS\nD. 4 us'
  r=self.client.post('/api/text',json={'raw':raw});self.assertEqual(r.status_code,200);self.assertEqual(self.ai.calls[0],(raw,{'output_style':'human','tii_mode':'guard'}));self.assertEqual(r.json()['image_assets'],['test-asset'])
 def test_no_image(self):
  for route in ('/api/image','/api/review'):self.assertEqual(self.client.post(route,json={}).status_code,404)
  self.assertEqual(self.client.post('/api/text',json={'raw':'x','image':'abc'}).status_code,422)
 def test_blank(self):self.assertEqual(self.client.post('/api/text',json={'raw':'  '}).status_code,422)
 def test_isolated_failure(self):
  with patch("sample_parser.checked_predict",side_effect=RuntimeError("injected request failure")):
   self.assertEqual(self.client.post("/api/text",json={"raw":"test"}).status_code,500)
  self.assertTrue(self.client.get("/health/ready").json()["ready"])
  self.assertEqual(self.client.post("/api/text",json={"raw":"test"}).status_code,200)
 def test_health(self):self.assertTrue(self.client.get('/health/ready').json()['ready'])
if __name__=='__main__':unittest.main()
