"""Deterministic Cartesian grammar and negative cases, no model/benchmark data."""
import sys,unittest,unicodedata,itertools,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'overlay'))
import sample_parser as sp
STEM='Giá trị (N)-PDU và 2×10⁸, µs, -1,25 có ý nghĩa gì?'
OPT={'A':'A. Graham Bell','B':'(N)-PDU','C':'2×10⁸ µs','D':'Nhiều lựa chọn đúng hay sai'}
TAIL='\nĐáp án:\n'+'\n'.join(k+'. '+v for k,v in OPT.items())
LABELS={
 'single_choice':['1','Một','Chọn duy nhất một đáp án','Chỉ chọn 1 phương án đúng','Single choice','SC','Chọn 1 đáp án đúng nhất','Chọn đáp án đúng'],
 'multi_answer':['Nhiều','Có nhiều đáp án đúng','Nhiều câu trả lời đúng','Chọn nhiều đáp án đúng nhất','Có thể chọn nhiều mục phù hợp','Chọn các phương án chính xác','Chọn tất cả các đáp án đúng','Chọn ít nhất 2 đáp án','Chọn nhiều hơn một đáp án','Multi-answer','MA'],
 'true_false':['Đúng hay sai?','Đúng hoặc Sai','Đúng / Sai','Sai hay đúng','Xác định mệnh đề đúng hay sai','Đánh giá đúng và sai','T/F','True or False','TF'],
}
BRACKETS=[('(',')'),('[',']'),('{','}'),('（','）'),('［','］'),('【','】'),('〈','〉'),('<','>'),('｛','｝'),('《','》')]
TRANSFORMS=[lambda s:s, str.upper,str.lower,lambda s:unicodedata.normalize('NFD',s),lambda s:sp._type_name(s),lambda s:s.replace(' ','\u00a0 \t')]
count=0
class Formats(unittest.TestCase):
 def test_matrix(self):
  global count
  for kind,labels in LABELS.items():
   for label,(a,b),f,layout in itertools.product(labels,BRACKETS,TRANSFORMS,range(4)):
    tag=a+f(label)+b
    prefix=[f'Câu hỏi {tag}: ',f'CÂU HỎI: {tag} ',f'{tag}\nCau hoi: ',f'**Câu hỏi {tag}:** '][layout]
    raw=prefix+STEM+(TAIL if kind!='true_false' else '')
    with self.subTest(kind=kind,prefix=prefix):
     q=sp.canonical_question(raw);self.assertEqual(q['question_type'],kind);self.assertEqual(q['question'],STEM);self.assertEqual(q['options'],OPT if kind!='true_false' else {'A':'Đúng','B':'Sai'});count+=1
 def test_guard_cases(self):
  for prefix in ['Câu hỏi: ','**Câu hỏi:** ','__Câu hỏi__: ','1. MCQ\nCâu hỏi: ','Câu hỏi [chọn đáp án đúng]: ']:
   for stem in ['Có nhiều thiết bị đúng hay sai trong hệ thống?','(N)-PDU là gì?','[TCP] là giao thức nào?','Tìm giá trị (chọn nhiều đáp án) trong biểu thức?','Nhiều thiết bị: chọn giá trị 1.','Một đáp án đúng hay sai?','**Nhiều thiết bị** có gì?']:
    with self.subTest(prefix=prefix,stem=stem):
     q=sp.canonical_question(prefix+stem+TAIL);self.assertEqual(q['question_type'],'single_choice');self.assertEqual(q['question'],stem);self.assertEqual(q['options'],OPT)
  for prefix in ['**Câu hỏi** (Nhiều câu trả lời đúng): ','Câu hỏi **(Có nhiều đáp án đúng)**: ','Câu hỏi nhiều câu trả lời đúng: ','Nhiều câu trả lời đúng: ','Câu hỏi (NHIỀU ĐÁP ÁN ĐÚNG): ']:
   with self.subTest(prefix=prefix):self.assertEqual(sp.canonical_question(prefix+STEM+TAIL)['question_type'],'multi_answer')
  for label in ['Chọn đúng 2 đáp án','Chọn 3 đáp án','Chọn tối đa 2 đáp án','Chọn một hoặc nhiều đáp án','Chọn nhiều đáp án đúng hay sai','Không chọn nhiều đáp án','Chọn đáp án theo cách X','Tự luận','Chọn 2 đến 3 đáp án']:
   with self.subTest(label=label),self.assertRaises(ValueError):sp.split_sample('Câu hỏi ('+label+'): '+STEM+TAIL)
  for prefix in ['[Chọn 1 đáp án] [Chọn nhiều đáp án] ','MCQ\nCâu hỏi (đúng hay sai): ','Câu hỏi (chọn nhiều đáp án: ']:
   with self.subTest(prefix=prefix),self.assertRaises(ValueError):sp.split_sample(prefix+STEM+TAIL)
  q=sp.canonical_question('Câu hỏi: '+STEM+'\n**ĐÁP ÁN:**\n**Ａ.** '+OPT['A']+'\n[c] '+OPT['C']+'\n(b) '+OPT['B']+'\nＤ．'+OPT['D']);self.assertEqual(q['options'],OPT)
  for raw in ['Câu hỏi (đúng hay sai): '+STEM+'\n**Câu hỏi (đúng hay sai):** '+STEM,'Câu hỏi: '+STEM+TAIL+'\n**A.** trùng']:
   with self.assertRaises(ValueError):sp.split_sample(raw)
 def test_latency(self):
  raw='Câu hỏi (có nhiều đáp án đúng): '+STEM+TAIL
  ts=[]
  for _ in range(1000):
   t=time.perf_counter_ns();sp.split_sample(raw);ts.append((time.perf_counter_ns()-t)/1000)
  print(f'BTC6 parse p50={statistics.median(ts):.1f} us; p95={sorted(ts)[949]:.1f} us (CPU only)')
if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Formats);r=unittest.TextTestRunner(verbosity=2).run(suite);print('Matrix successful:',count);raise SystemExit(not r.wasSuccessful())
