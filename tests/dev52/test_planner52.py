import sys,unittest,random,itertools,threading,os
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
for d in ('overlay','image_app','tests/dev51','tests/dev34','tests/dev32','tests/dev31','tests/dev30'):sys.path.insert(0,str(ROOT/d))
from fullbook.bridge import blocks
from planner52 import probe,warmup
from gate52 import CalcGate
from bitplan52 import poly
from sample_parser import split_sample

def raw(stem,opts,kind='single_choice'):
    tag={'single_choice':'Chọn 1 đáp án','multi_answer':'Chọn nhiều đáp án','true_false':'Đúng/sai'}[kind]
    return 'Câu 1. ('+tag+')\n'+stem+'\n'+'\n'.join(k+'. '+s for k,s in zip('ABCD',opts))

def stuff(data,n):
    # Independent oracle: split original runs and append the zero after each n ones.
    import re
    return re.sub(r'1+',lambda m:('1'*n+'0')*(len(m[0])//n)+'1'*(len(m[0])%n),data)
def crc(data,g):
    d=int(data,2)<<(len(g)-1);p=int(g,2)
    while d.bit_length()>=p.bit_length():d^=p<<(d.bit_length()-p.bit_length())
    return format(d,'0'+str(len(g)-1)+'b')

def permute(s,options,truth,rng,kind='single_choice'):
    order=list(range(len(options)));rng.shuffle(order)
    return raw(s,[options[i] for i in order],kind),''.join(k for k,i in zip('ABCD',order) if i in truth)

class Contracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.b={'matched_blocks':set(blocks()),'mismatched_blocks':set()};warmup();cls.g=CalcGate(cls.b,'shadow');cls.rng=random.Random(5201)
 def assertCandidate(self,q,expected):
    r=probe(q,self.b);self.assertEqual(r['candidate'],expected,r);self.assertFalse(r['automatic_answer_allowed']);self.assertEqual(r['model_calls'],0);self.assertTrue(r['source_ids']);return r
 def test_rate_bound_variation(self):
    rng=random.Random(1)
    for n,l in itertools.product((64,96,256,512),(25,50,80,125)):
        v=F(n*100,l);s=f'Khung CSMA/CD có chiều dài {n} bit trên tuyến cáp dài {l} m. Áp dụng công thức rút gọn của giáo trình, tốc độ bit phải nhỏ hơn giá trị nào?'
        # exact values in bit/s, avoid locale ambiguity or rounded answers.
        if v.denominator!=1:continue
        o=[f'{int(v)*1000000} bit/s',f'{int(v)*2000000} bit/s',f'{int(v)*100000} bit/s',f'{int(v)*3000000} bit/s']
        q,g=permute(s,o,{0},rng);self.assertCandidate(q,g)
 def test_fixed_width_and_time(self):
    rng=random.Random(2)
    for n,w in itertools.product((3,5,9,16),(7,8,11)):
        q,g=permute(f'Một chuỗi {n} ký tự, mỗi ký tự dùng {w} bit, có bao nhiêu bit?',[str(n*w),str(n*w+1),str(n*w+2),str(n*w+3)],{0},rng);self.assertCandidate(q,g)
    for r in (125,200,250,500,1000):
        n=1000//r;q,g=permute(f'Tốc độ bit {r} kbit/s. Tính chu kỳ bit?',[f'{n} μs',f'{n+1} μs',f'{n+2} μs',f'{n+3} μs'],{0},rng);self.assertCandidate(q,g)
 def test_bit_program_order(self):
    rng=random.Random(3)
    for _ in range(32):
        d=''.join(rng.choice('01') for i in range(9));even=rng.choice((True,False));n=rng.choice((2,3,4,5));p=str(d.count('1')%2 if even else 1-d.count('1')%2);v=stuff(d+p,n)
        s=f'Cho chuỗi bit nguồn là {d}; thêm bit parity {"chẵn" if even else "lẻ"} vào cuối; nhồi bit sau mỗi {n} bit 1 liên tiếp; tính chuỗi bit cuối cùng?'
        o=[v,'0'+v,v+'1','1'+v+'0'];q,g=permute(s,o,{0},rng);self.assertCandidate(q,g)
 def test_crc_named_scopes(self):
    rng=random.Random(4)
    for _ in range(24):
        d=''.join(rng.choice('01') for i in range(8));even=rng.choice((True,False));g,p=rng.choice((('1011','x^3 + x + 1'),('10011','x^4 + x + 1'),('111','x^2 + x + 1')));pbit=str(d.count('1')%2 if even else 1-d.count('1')%2);word=d+pbit;remainder=crc(word,g);ones=(word+remainder).count('1');correct=rng.choice((True,False));claim=ones if correct else ones+1
        s=f'Khẳng định sau đúng hay sai: Cho chuỗi bit nguồn {len(d)} bit U = {d}. Thêm 1 bit parity {"chẵn" if even else "lẻ"} vào cuối U để tạo chuỗi {len(word)} bit V, sau đó dùng V làm đầu vào cho CRC với đa thức sinh G = {p} (nhị phân {g}), thì phần dư R ({len(g)-1} bit) bằng {remainder} và tổng số bit 1 trong dãy gửi đi D = P + R ({len(word+remainder)} bit) bằng {claim}.'
        self.assertCandidate(raw(s,['Đúng','Sai'],'true_false'),'A' if correct else 'B')
 def test_multi_option_proof(self):
    rng=random.Random(5)
    for n in (2,3,4,6):
        s=f'Giao thức sử dụng quy tắc nhồi bit với ngưỡng n = {n} (khi gửi, nếu có {n} bit 1 liên tiếp thì chèn thêm 1 bit 0 ngay sau đó; khi nhận, nếu sau {n} bit 1 liên tiếp là 0 thì tách bỏ bit 0 đó, còn nếu là 1 thì báo lỗi). Các nhận định nào sau đây đúng?'
        for i in range(4):
            d='1'*(n+i)+'0011';wire=stuff(d,n);wrong='0'+d;opts=[f'Dãy nguồn {d} ({len(d)} bit) sau khi nhồi bit sẽ trở thành dãy truyền đi dài {len(wire)} bit là {wire}.',f'Nếu bên nhận thu được dãy {"0"+"1"*(n+1)+"0"}, bộ giải mã phát hiện dữ liệu chắc chắn bị lỗi vì xuất hiện {n+1} bit 1 liên tiếp.',f'Nếu bên nhận thu được dãy hợp lệ {wire}, dãy thông tin nguồn khôi phục sau khi tách bit là {wrong}.',f'Trong mọi dãy bit truyền đi hợp lệ theo quy tắc này, không thể xuất hiện liên tiếp {n+1} bit 1 liền nhau.']
            q,g=permute(s,opts,{0,1,3},rng,'multi_answer');r=self.assertCandidate(q,g);self.assertEqual(set(r['checks'].values()),{'PASS','FAIL'})
            q=raw(s,[*opts[:3],'Một nhận định không được chứng minh'],'multi_answer');self.assertIsNone(probe(q,self.b)['candidate'])
 def test_rejections(self):
    s='Tốc độ bit 250 kbit/s. Tính chu kỳ bit?';o=['4 μs','3 μs','5 μs','6 μs'];q=raw(s,o)
    p=self.assertCandidate(q,'A')
    for v in [raw(s+' Trừ một trường hợp đặc biệt.',o),raw(s,o[:3]+['4 μs']),raw(s,o[:3]+['không thể xác định']),raw(s.replace('250','0'),o),raw(s.replace('kbit/s','kbaud'),o),raw(s+' Hình 2.3.',o),raw(s.replace('250','1.000'),o),raw(s,['4 ms','3 μs','5 μs','6 μs'])]:self.assertIsNone(probe(v,self.b)['candidate'])
    self.assertIsNone(probe(q,{'matched_blocks':set(blocks())-set(p['source_ids'])})['candidate'])
    self.assertIsNone(probe(q,dict(self.b,mismatched_blocks=p['source_ids']))['candidate'])
    self.assertIsNone(probe(raw('Cho chuỗi bit nguồn là 11110000; thêm bit parity chẵn vào cuối; thêm bit parity lẻ vào cuối; tính tổng số bit?',['1','2','3','4']),self.b)['candidate'])
    for bad in ('x^3 + x^3 + 1','x^3 + x','x^99 + 1','x^3 - 1'):
        with self.assertRaises(ValueError):poly(bad)
 def test_gate_trial_shadow_and_native_failure(self):
    q=raw('Tốc độ bit 250 kbit/s. Tính chu kỳ bit?',['4 μs','3 μs','5 μs','6 μs']);g=CalcGate(self.b,'trial',Mock(return_value={}))
    self.assertEqual(g.run(q)['route'],'DEV52_CALC');self.assertEqual(g.run(q)['answer'],'A')
    self.assertIsNone(g.run(q,allow_trial=False));self.assertTrue(g.last['eligible']);self.assertFalse(g.last['served'])
    self.assertIsNone(g.run(q,budget_ms=0));self.assertFalse(g.tripped)
    g.native_check=Mock(side_effect=RuntimeError);self.assertIsNone(g.run(q));self.assertTrue(g.tripped);self.assertIsNone(g.run(q))
    g=CalcGate(self.b,'shadow',Mock(side_effect=AssertionError));self.assertIsNone(g.run(q));self.assertTrue(g.last['eligible']);g.native_check.assert_not_called()
    g.mode='off';self.assertIsNone(g.run(q));self.assertFalse(g.last['eligible'])
 def test_gate_tampered_proof(self):
    q=raw('Tốc độ bit 250 kbit/s. Tính chu kỳ bit?',['4 μs','3 μs','5 μs','6 μs']);p=probe(q,self.b)
    for changed in (dict(p,candidate='D'),dict(p,source_ids=['b00001']),dict(p,raw_sha256='0'*64),dict(p,model_calls=1)):
        g=CalcGate(self.b,'trial',Mock(return_value={}))
        with patch('gate52.probe',return_value=changed):self.assertIsNone(g.run(q));self.assertTrue(g.tripped);g.native_check.assert_not_called()
 def test_service_fallback_exact(self):
    import dev51_service as s
    q=raw('Tốc độ bit 250 kbit/s. Tính chu kỳ bit?',['4 μs','3 μs','5 μs','6 μs']);obj=s.FinalService.__new__(s.FinalService);obj.request_lock=threading.Lock();obj.guard_lock=threading.Lock();obj.visual_lock=threading.Lock();obj.visual=None;obj.gate=None;obj.compat_mode='trial';obj.calc52=CalcGate(self.b,'trial',Mock(return_value={}))
    with patch.dict(os.environ,{'AI4I_DEV51_COMPAT':'trial','AI4I_DEV52_MODE':'trial'}),patch.object(s.text_service.prior._original,'solve',return_value={'baseline':True}) as f,patch.object(s,'original_output_ok',return_value=True):
        self.assertEqual(obj.solve(q)['route'],'DEV52_CALC');f.assert_not_called()
        obj.calc52.mode='shadow';self.assertEqual(obj.solve(q),{'baseline':True});f.assert_called_once_with(obj,q)
if __name__=='__main__':raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Contracts)).wasSuccessful())
