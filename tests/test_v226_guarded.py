"""New synthetic developer cases (not held-out evaluation). Exact rational oracle.
Exercise numerical changes, units, scope order, answer permutation, ambiguity and rejection.
"""
import random, unittest, os, time, statistics, json
from unittest.mock import patch
from types import SimpleNamespace
from fractions import Fraction as F
from fullbook.compiler import guarded
from fullbook.compiler.runtime import warmup,probe
from fullbook.bridge import blocks

# Standalone CPU fixture, not a claim that FTReady provenance has been verified here.
BIND={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
def q(stem,opts):return {'question':stem,'question_type':'single_choice','options':dict(zip('ABCD',opts))}

def numeric_options(n,unit,rng):
    vals=[n,n+1,n+7,n+17]
    if len(set(vals))!=4:raise ValueError('test distractor collision')
    rng.shuffle(vals);return [str(x)+' '+unit for x in vals],'ABCD'[vals.index(n)]

class Guarded(unittest.TestCase):
 @classmethod
 def setUpClass(cls):warmup()
 def test_mutation(self):
    rng=random.Random(2261401);lat=[];ncase=0;timeouts=0
    for i in range(50):
     p=rng.randint(12,220);o=rng.randint(2,31);r=rng.choice([100,200,400,800]);t=(p+o)*8000//r
     l=rng.randint(2,40)*200;c=200000000;prop=l//200;other=rng.randint(2,30)
     bw=rng.randint(3,60);bits=rng.randint(1,5);levels=2**bits;snr=2**bits-1
     clauses=[
       (f'Một khung có dữ liệu {p} byte, phụ trợ {o} byte; tốc độ bit {r} kbit/s. Không có khoảng nghỉ. Tính thời gian phát khung?',t,'μs'),
       (f'Trên một liên kết có tốc độ bit {r} kbit/s, trạm gửi dữ liệu {p} byte và phụ trợ {o} byte lên đường truyền. Không tính khoảng nghỉ. Tính thời gian phát khung?',t,'μs'),
       (f'Tốc độ bit {r} kbit/s. Tính chu kỳ bit?',float(F(1000,r)),'μs'),
       (f'Chỉ xét một chiều. Đường truyền dài {l} m, tốc độ lan truyền {c} m/s. Tính thời gian lan truyền?',prop,'μs'),
       (f'Kênh không nhiễu, băng thông {bw} kHz, số mức tín hiệu {levels}. Tính tốc độ bit tối đa?',2*bw*bits,'kbit/s'),
       (f'Kênh có nhiễu, băng thông {bw} kHz, S/N tuyến tính {snr}. Theo Shannon, tốc độ bit tối đa là bao nhiêu?',bw*bits,'kbit/s'),
       (f'Trên một tuyến duy nhất, các trễ nối tiếp gồm thời gian phát và lan truyền một chiều. Dữ liệu {p} byte, phụ trợ {o} byte, tốc độ bit {r} kbit/s, chiều dài {l} m, vận tốc lan truyền {c} m/s, tổng các trễ khác {other} μs. Tính tổng độ trễ đầu cuối?',t+prop+other,'μs'),
       (f'Kênh tham chiếu có nhiễu, băng thông 99 kHz và S/N tuyến tính 7. Kênh đích không nhiễu có băng thông {bw} kHz và {levels} mức trạng thái. Tính tốc độ truyền bit tối đa của kênh đích?',2*bw*bits,'kbit/s'),
       (f'Kênh đích không nhiễu, băng thông 77 kHz và 16 mức tín hiệu. Kênh tham chiếu có nhiễu, băng thông {bw} kHz và S/N tuyến tính {snr}. Tính dung lượng kênh của kênh tham chiếu?',bw*bits,'kbit/s'),
     ]
     for stem,v,unit in clauses:
      opts,label=numeric_options(v,unit,rng);question=q(stem,opts)
      # Correctness is independent of host scheduling. Disable only the final wall-clock
      # gate in this test call; keep all source, semantic, arithmetic and matching checks.
      out=guarded.candidate(question,BIND,budget_ms=float('inf'))
      self.assertEqual(out.get('answer'),label,(stem,out));self.assertTrue(all(x=='PASS' for x in out['contract_states'].values()));ncase+=1
      # Separately exercise the actual default runtime budget on every same input.
      start=time.monotonic();live=guarded.candidate(question,BIND);lat.append((time.monotonic()-start)*1000)
      if live.get('status')=='solved':
       self.assertEqual(live.get('answer'),label,(stem,live));self.assertTrue(all(x=='PASS' for x in live['contract_states'].values()))
      else:
       self.assertEqual(live,{'status':'unsupported','reason':'budget'},(stem,live));timeouts+=1
       print('GUARD_BUDGET_ABSTAIN',json.dumps({'stem':stem,'elapsed_ms':lat[-1]},ensure_ascii=False))
    print('GUARD_MUTATION',json.dumps({'cases':ncase,'wrong':0,'default_budget_ms':80,'default_solved':ncase-timeouts,'default_budget_abstentions':timeouts,'p50_ms':statistics.median(lat),'p95_ms':sorted(lat)[int(.95*len(lat))-1],'max_ms':max(lat)}))
 def test_budget_fail_closed(self):
    question=q('Tốc độ bit 500 kbit/s. Tính chu kỳ bit?',['2 μs','3 μs','4 μs','5 μs'])
    self.assertEqual(guarded.candidate(question,BIND,budget_ms=float('inf')).get('answer'),'A')
    # Replace only guarded.py's clock, never the production clock or other modules.
    with patch.object(guarded,'time',SimpleNamespace(monotonic=iter([1.0,1.081]).__next__)):
     result=guarded.candidate(question,BIND)
    self.assertEqual(result,{'status':'unsupported','reason':'budget'})
 def test_abstention(self):
    stem='Một khung có dữ liệu 20 byte, phụ trợ 5 byte; tốc độ bit 200 kbit/s. Không có khoảng nghỉ. Tính thời gian phát khung?'
    opts=['1000 μs','2000 μs','3000 μs','4000 μs']
    bad=[stem.replace('Không có khoảng nghỉ. ','Có khoảng nghỉ không rõ. '),stem.replace('20 byte','20,5 bit'),stem.replace('200 kbit/s','200 kbaud'),stem.replace('200 kbit/s','200 MB/s'),stem.replace('phụ trợ 5 byte','phụ trợ 5 byte và CRC 2 byte'),stem.replace('20 byte','0 byte').replace('5 byte','0 byte'),stem.replace('Tính thời gian phát khung','Không tính thời gian phát khung'),stem+' Kênh khác có tốc độ 300 kbit/s.', 'Kênh không nhiễu, băng thông 10 kHz, số mức tín hiệu 3. Tính tốc độ bit tối đa?', 'Kênh có nhiễu, băng thông 10 kHz, S/N 7. Tính tốc độ bit tối đa?', 'Kênh chính không nhiễu có băng thông 15 kHz và 8 mức tín hiệu. Kênh chính có nhiễu, băng thông 40 kHz và S/N tuyến tính 3. Tốc độ bit tối đa của kênh chính là bao nhiêu?', 'Chỉ xét một chiều. Tuyến cáp dài 100 m, vận tốc lan truyền 400000000 m/s. Tính thời gian lan truyền?', 'Trên cùng tuyến, các trễ nối tiếp gồm thời gian phát và lan truyền một chiều. Dữ liệu 20 byte, phụ trợ 5 byte, tốc độ bit 200 kbit/s, chiều dài 200 m, vận tốc lan truyền 200000000 m/s. Tính tổng thời gian đầu cuối?']
    for s in bad:self.assertNotEqual(guarded.candidate(q(s,opts),BIND).get('status'),'solved',s)
    for oo in (['1000 μs','1 ms','3000 μs','4000 μs'],['999 μs','2000 μs','3000 μs','4000 μs'],['1000 μs','2000 μs','không biết','4000 μs']):self.assertNotEqual(guarded.candidate(q(stem,oo),BIND).get('status'),'solved')
    self.assertNotEqual(guarded.candidate(q(stem,opts),{'matched_blocks':frozenset(),'matched_assets':frozenset()}).get('status'),'solved')
    self.assertNotEqual(guarded.candidate({**q(stem,opts),'description':'hình'},BIND).get('status'),'solved')
 def test_audit(self):
    x=probe(q('Một khung có dữ liệu 20 byte, phụ trợ 5 byte; tốc độ bit 200 kbit/s. Không có khoảng nghỉ. Tính thời gian phát khung?',['1000 μs','2000 μs','3000 μs','4000 μs']),BIND)
    self.assertEqual(x['contract_v31']['status'],'PASS');self.assertFalse(x['automatic_answer_allowed'])
 def test_mode(self):
    from unittest.mock import patch
    guarded.configure(BIND)
    x=q('Tốc độ bit 500 kbit/s. Tính chu kỳ bit?',['2 μs','3 μs','4 μs','5 μs'])
    for mode in ('off','shadow','compare_all'):
     with patch.dict(os.environ,{'AI4I_V226_MODE':mode}):self.assertEqual(guarded.native_candidate(x)['status'],'unsupported')
    with patch.dict(os.environ,{'AI4I_V226_MODE':'guard'}),patch.object(guarded,'time',SimpleNamespace(monotonic=lambda:1.0)):self.assertEqual(guarded.native_candidate(x)['answer'],'A')
    guarded.configure(None)

if __name__=='__main__':unittest.main(verbosity=2)
