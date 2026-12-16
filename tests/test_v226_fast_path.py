import unittest,os,random,json,statistics
from unittest.mock import patch
from fractions import Fraction as F
from pathlib import Path
from fullbook.compiler import guarded
from fullbook.compiler.runtime import warmup
from fullbook.bridge import blocks
from fullbook.compiler.reader_proof import signature,audit
from sample_parser import split_sample
BIND={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
def q(stem,opts):return {'question':stem,'question_type':'single_choice','options':dict(zip('ABCD',opts))}
class Fast(unittest.TestCase):
 @classmethod
 def setUpClass(cls):warmup()
 def test_diagnostics(self):
  for c in json.loads((Path(__file__).parent/'v226_dev256_cases.json').read_text())[-4:]:
   k,s,o=split_sample(c['raw']);question={'question':s,'question_type':k[1],'options':o}
   with patch.dict(os.environ,{'AI4I_V226_PLAN_FAST':'off'}):self.assertNotEqual(guarded.candidate(question,BIND)['status'],'solved')
   with patch.dict(os.environ,{'AI4I_V226_PLAN_FAST':'guard'}):
    r=guarded.candidate(question,BIND,budget_ms=float('inf'));self.assertEqual(r.get('answer'),c['answer'],r);self.assertTrue(r['rule'].startswith('v226_plan_fast_'))
 def test_mutations(self):
  rng=random.Random(262);lat=[];n=0;abstain=0
  with patch.dict(os.environ,{'AI4I_V226_PLAN_FAST':'guard'}):
   for i in range(50):
    p,o=rng.randint(10,200),rng.randint(1,20);rate=rng.choice([100,200,400,500,800]);length=rng.randint(1,20)*200;bw=rng.randint(2,50);bits=rng.randint(1,5)
    pre=rng.choice(['Kỹ sư ghi vào nhật ký','Thông số ghi trên phiếu kỹ thuật','Nhật ký của kỹ sư','Sổ vận hành ghi'])+': '
    for stem,value,u in [(f'{p} byte dữ liệu, {o} byte phụ trợ, tốc độ bit {rate} kbit/s, không có khoảng nghỉ. Tính thời gian phát khung?',(p+o)*8000//rate,'μs'),(f'tốc độ bit {rate} kbit/s. Tính chu kỳ bit?',float(F(1000,rate)),'μs'),(f'chiều dài tuyến {length} m, vận tốc lan truyền 200000000 m/s; chỉ xét chiều đi. Tính thời gian lan truyền?',length//200,'μs'),(f'kênh không nhiễu, băng thông {bw} kHz, số mức tín hiệu {2**bits}. Tính tốc độ bit tối đa?',2*bw*bits,'kbit/s'),(f'kênh có nhiễu, băng thông {bw} kHz, S/N tuyến tính {2**bits-1}. Tính tốc độ bit tối đa?',bw*bits,'kbit/s')]:
     vals=[value,value+1,value+7,value+17];rng.shuffle(vals);label='ABCD'[vals.index(value)];question=q(pre+stem,[f'{x} {u}' for x in vals]);r=guarded.candidate(question,BIND,budget_ms=float('inf'));self.assertEqual(r.get('answer'),label,(stem,r));n+=1
     live=guarded.candidate(question,BIND)
     if live['status']=='solved':self.assertEqual(live['answer'],label);lat.append(live['latency_ms'])
     else:self.assertEqual(live.get('reason'),'budget');abstain+=1
  print('PLAN_FAST_MUTATIONS',json.dumps({'cases':n,'wrong':0,'budget_abstentions':abstain,'p50_ms':statistics.median(lat),'max_ms':max(lat)}))
 def test_rejections(self):
  stem='Sổ kỹ thuật ghi: 20 byte dữ liệu, 5 byte phụ trợ, tốc độ bit 200 kbit/s, không có khoảng nghỉ. Tính thời gian phát khung?';opts=['1000 μs','2000 μs','3000 μs','4000 μs']
  with patch.dict(os.environ,{'AI4I_V226_PLAN_FAST':'guard'}):
   for bad in [stem.replace('không có khoảng nghỉ','có khoảng nghỉ'),stem.replace('20 byte','20 byte và CRC 2 byte'),stem.replace('200 kbit/s','200 kbaud'),stem.replace('Tính thời gian','Không tính thời gian'),stem+' Kênh khác có tốc độ 500 kbit/s.',stem.replace('20 byte','0 byte').replace('5 byte','0 byte'),stem.replace('20 byte','20,5 byte'),stem.replace('Sổ kỹ thuật ghi:','Sổ kỹ thuật ghi: nếu kênh dự phòng hỏng,')]:
    self.assertNotEqual(guarded.candidate(q(bad,opts),BIND)['status'],'solved',bad)
   for bad in [['1000 μs','1 ms','3000 μs','4000 μs'],['999 μs','2000 μs','3000 μs','4000 μs']]:self.assertNotEqual(guarded.candidate(q(stem,bad),BIND)['status'],'solved')
   self.assertNotEqual(guarded.candidate(q(stem,opts),{'matched_blocks':frozenset(),'matched_assets':frozenset()})['status'],'solved')
 def test_reader_units(self):
  self.assertEqual(signature('Điện áp danh định là 200 mV.'),signature('Điện áp danh định bằng 0,2 V.'));self.assertNotEqual(signature('Điện áp danh định là 200 V.'),signature('Điện áp danh định là 200 mV.'))
  for s in ['Điện áp tối thiểu là 200 mV.','Điện áp danh định là 200 mV đến 400 mV.','Điện áp danh định không bằng 200 mV.','Điện áp danh định là 200 mV khi tải thấp.']:self.assertIsNone(signature(s),s)
 def test_reader_source_and_polarity(self):
  raw='Câu 1. (Chọn nhiều đáp án)\nNhững nhận định nào SAI về RS-422?\nA. Điện áp danh định là 200 V\nB. Dòng điện danh định là 50 A';txt='Điện áp danh định là 200 mV. Dòng điện danh định là 50 mA.';scope=('chapter','RS-422');b={'text':txt,'heading_path':list(scope),'pdf_pages':[1]};h={'A':[{'source':'x','start':0,'end':len(txt),'text':txt}],'B':[{'source':'x','start':0,'end':len(txt),'text':txt}]}
  with patch('fullbook.compiler.reader_proof.blocks',return_value={'x':b}),patch('fullbook.compiler.reader_proof.scope_for',return_value=(scope,'RS-422')):
   r=audit(raw,{'binding':{'matched_blocks':['x']}},h);self.assertEqual(r['candidate'],['A','B'],r);self.assertFalse(r['automatic_answer_allowed']);self.assertIsNone(audit(raw,{'binding':{'matched_blocks':[]}},h)['candidate'])
if __name__=='__main__':unittest.main(verbosity=2)
