import itertools,json,os,unittest,statistics,time
from pathlib import Path
from unittest.mock import patch
from fractions import Fraction as F
from fullbook.compiler.semantic_claim import (audit,reviewed_index,compile_claim,relation,Atom,State,native_candidate)
from fullbook.bridge import blocks
from sample_parser import split_sample,_scope
BIND={'matched_blocks':set(blocks()),'matched_assets':set()}
CASES=json.loads((Path(__file__).parent/'v226_dev256_cases.json').read_text())
RAW=next(x['raw'] for x in CASES if x['id']=='cf-source-02')
def raw(entity,opts,pol='SAI',kind='Chọn nhiều đáp án'):
 return f'Câu 1. ({kind})\nTheo giáo trình, những nhận định nào {pol} về {entity}?\n'+'\n'.join(k+'. '+v for k,v in zip('ABCDEF',opts))
class TestSemantic(unittest.TestCase):
 @classmethod
 def setUpClass(cls):reviewed_index()
 def test_reviewed(self):
  self.assertIn('rs-422',reviewed_index());self.assertIn('as-i',reviewed_index());self.assertNotIn('modbus plus',reviewed_index()) # inherited flagged page 205
 def test_target(self):
  r=audit(RAW,BIND);self.assertEqual(r['candidate'],['B','D']);self.assertFalse(r['automatic_answer_allowed']);self.assertEqual([x['state'] for x in r['checks'].values()],['PASS','FAIL','PASS','FAIL'])
 def test_permutations(self):
  _,_,o=split_sample(RAW);n=0;lat=[]
  for perm in itertools.permutations(o):
   for pol in ['SAI','ĐÚNG','KHÔNG ĐÚNG']:
    rr=raw('RS-422',[o[k] for k in perm],pol);r=audit(rr,BIND);truth={'A','C'} if pol=='ĐÚNG' else {'B','D'};expected=[k for k,v in zip('ABCD',perm) if v in truth];self.assertEqual(r['candidate'],expected,r);lat.append(r['latency_ms']);n+=1
  print('SEMANTIC_PERMUTATIONS',json.dumps({'cases':n,'p50_ms':statistics.median(lat),'max_ms':max(lat)}))
 def test_unit_and_threshold(self):
  _,_,o=split_sample(RAW);lat=[];n=0
  for v in [1,2,3,5,10,20,50,100,200,500]:
   for val in [f'{v} V',f'{v*1000} mV']:
    for op in ['tối thiểu','ít nhất','lớn hơn','không nhỏ hơn']:
     r=audit(raw('RS-422',[o['A'],o['B'],o['C'],'Điện áp chênh lệch ở đầu thu '+op+' '+val]),BIND);self.assertEqual(r['candidate'],['B','D'],r);lat.append(r['latency_ms']);n+=1
  print('SEMANTIC_NUMERIC_VARIANTS',json.dumps({'cases':n,'p50_ms':statistics.median(lat),'max_ms':max(lat)}))
 def test_witness_abstain(self):
  _,_,o=split_sample(RAW)
  for val in ['tối thiểu 200 mV','tối thiểu 0,2 V','tối thiểu 100 mV','là 200 mV','tối thiểu 200 mA','tối thiểu 200 V khi có tải','tối thiểu 200 MV','xấp xỉ 200 V']:
   r=audit(raw('RS-422',[o['A'],o['B'],o['C'],'Điện áp chênh lệch ở đầu thu '+val]),BIND);self.assertIsNone(r['candidate'],(val,r))
 def test_asi_source(self):
  for maxval in ['100 m','0,1 km','100 mét']:
   q=raw('AS-i',['Chiều dài tổng cộng của cáp truyền tối đa '+maxval,'Tốc độ truyền là 167 kbit/s','Thời gian bit là 60 μs','Tốc độ truyền là 167 Mbit/s'],'ĐÚNG');self.assertEqual(audit(q,BIND)['candidate'],['A','B'])
  q=raw('AS-i',['Chiều dài tổng cộng của cáp truyền tối đa 200 m','Tốc độ truyền là 0,167 Mbit/s','Thời gian bit là 6 μs','Tốc độ truyền là 1 Mbit/s'],'SAI');self.assertEqual(audit(q,BIND)['candidate'],['A','D'])
 def test_state_and_negation(self):
  q=raw('RS-422',['Không dùng điện áp chênh lệch đối xứng','Điện áp chênh lệch âm ứng với logic 1','Điện áp chênh lệch dương ứng với logic 0','Điện áp chênh lệch âm ứng với logic 0'],'SAI');self.assertEqual(audit(q,BIND)['candidate'],['A','D'])
 def test_scope_and_conditions(self):
  for q in [RAW.replace('RS-422?','RS-485?'),RAW.replace('RS-422?','RS-422 khi có tải?'),RAW.replace('không cần bộ lặp','cần bộ lặp'),RAW.replace('SAI về','SAI nhất về'),RAW.replace('logic 1','logic 1 khi có tải'),RAW.replace('Dùng điện áp chênh lệch đối xứng','Dùng điện áp chênh lệch đối xứng hoặc cáp quang')]:self.assertIsNone(audit(q,BIND)['candidate'])
  self.assertIsNone(audit(RAW,{'matched_blocks':set()})['candidate']);self.assertIsNone(audit(RAW,BIND,budget_ms=0)['candidate'])
 def test_fusion_offsets(self):
  r=audit(RAW,BIND);hints={}
  for label,c in r['checks'].items():
   p=c['proofs'][0];b=blocks()[p['source']]['text'];hints[label]=[{'source':p['source'],'start':p['start'],'end':p['end'],'text':b[p['start']:p['end']],'null_margin':1.0}]
  x=audit(RAW,BIND,hints);self.assertTrue(x['reader_complete']);self.assertEqual(x['candidate'],['B','D']);self.assertFalse(x['automatic_answer_allowed'])
  hints['D'][0]['start']+=1;self.assertFalse(audit(RAW,BIND,hints)['reader_complete']);hints['D'][0]['source']='b00581';self.assertFalse(audit(RAW,BIND,hints)['reader_complete'])
 def test_open_world(self):
  self.assertEqual(relation(Atom('x','witness',F(2)),Atom('x','min',F(1))),State.UNKNOWN)
  self.assertEqual(relation(Atom('x','exact_max',F(2)),Atom('x','max',F(3))),State.FAIL)
  self.assertEqual(relation(Atom('x','exact_max',F(2)),Atom('x','le',F(3))),State.PASS)
  self.assertEqual(relation(Atom('x','range',(F(1),F(2))),Atom('x','range',(F(0),F(3)))),State.PASS)
  self.assertEqual(relation(Atom('x','range',(F(1),F(2))),Atom('x','range',(F(3,2),F(3)))),State.FAIL)
  self.assertEqual(relation(Atom('x','eq',F(1),'a'),Atom('x','eq',F(1),'b')),State.UNKNOWN)
 def test_native_opt_in(self):
  kind,stem,opts=split_sample(RAW);q={'question':stem,'question_type':kind[1],'options':opts};token=_scope.set((kind,stem,opts))
  try:
   with patch.dict(os.environ,{'AI4I_V226_SEMANTIC_CLAIM':'off'}):self.assertEqual(native_candidate(q,BIND)['status'],'unsupported')
   with patch.dict(os.environ,{'AI4I_V226_SEMANTIC_CLAIM':'guard'}):
    self.assertEqual(native_candidate(q,BIND)['answer'],'B,D');self.assertEqual(native_candidate({**q,'description':'hình'},BIND)['status'],'unsupported')
  finally:_scope.reset(token)
if __name__=='__main__':unittest.main()
