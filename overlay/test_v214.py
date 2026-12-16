import unittest,sys,subprocess,random
import knowledge_v214 as k,calc_v214 as c,v214_overlay as o
from ai4industry.scoring import parse
from ai4industry.competition import parse_raw

def q(s,opts,kind='single_choice',desc=None):return dict(question=s,options=dict(zip('ABCD',opts)),question_type=kind,description=desc)
class Tests(unittest.TestCase):
 def check(self,s,opts,a,kind='single_choice'):
  x=q(s,opts,kind);r=o.expansion(x);self.assertEqual(r.get('answer'),a,r);self.assertIsNotNone(parse(a,x));self.assertTrue(r['derivation'])
 def no(self,s,opts,kind='single_choice',desc=None):self.assertNotEqual(o.expansion(q(s,opts,kind,desc))['status'],'solved')
 def test_all_records(self):
  for i,r in enumerate(k.RECORDS):
   with self.subTest(id=r['id']):
    if r['kind']=='number':opts=[str(r['value']+j)+' '+r['unit'] for j in range(4)]
    else:opts=[r['value'],'khác loại','loại thứ hai','loại thứ ba']
    correct=opts[0];random.Random(i).shuffle(opts);self.check(r['subject'][0]+' '+r['relation'][0]+'?',opts,'ABCD'[opts.index(correct)])
 def test_osi(self):self.check('Theo giáo trình, mô hình ISO/OSI có mấy lớp?',['5','7','3','9'],'B')
 def test_reverse(self):self.check('Số tầng của mô hình OSI?',['5','6','7','8'],'C')
 def test_osi_layer(self):self.check('Lớp 4 của OSI được gọi là gì?',['Network','Transport','Session','Physical'],'B')
 def test_osi_false(self):self.check('Mô hình OSI có 6 lớp.',['Đúng','Sai'],'False','true_false')
 def test_osi_true(self):self.check('OSI gồm 7 lớp.',['Sai','Đúng'],'True','true_false')
 def test_osi_negation(self):self.no('OSI không có 7 lớp.',['Đúng','Sai'],'true_false')
 def test_tf_unit(self):self.no('OSI có 7 bit.',['Đúng','Sai'],'true_false')
 def test_csma(self):self.check('Trong ví dụ mã hóa CSMA/CA, mức điện áp cao lấn át mức thấp.',['Đúng','Sai'],'True','true_false')
 def test_csma_reverse(self):self.check('Trong ví dụ CSMA/CA, mức điện áp thấp sẽ lấn át mức cao.',['Đúng','Sai'],'False','true_false')
 def test_global(self):self.no('Mức điện áp cao luôn lấn át mức thấp.',['Đúng','Sai'],'true_false')
 def test_no_context(self):self.no('Trong ví dụ của sách, mức điện áp cao lấn át mức thấp.',['Đúng','Sai'],'true_false')
 def test_unit_convert(self):self.check('MBP có tốc độ truyền bao nhiêu?',['30 kbit/s','31250 bit/s','3 Mbit/s','20 kbit/s'],'B')
 def test_duplicate_unit(self):self.no('MBP có tốc độ truyền bao nhiêu?',['31,25 kbit/s','31250 bit/s','3 Mbit/s','20 kbit/s'])
 def test_byte_rate(self):self.no('MBP có tốc độ truyền bao nhiêu?',['31,25 kB/s','31250 bit/s','3 Mbit/s','20 kbit/s'])
 def test_wrong_unit(self):self.no('MBP có tốc độ truyền bao nhiêu?',['31,25 kbit/s','20 m','3 Mbit/s','20 kbit/s'])
 def test_condition(self):self.no('Một đoạn RS-485 có bộ lặp hỗ trợ tối đa bao nhiêu trạm?',['8','16','32','64'])
 def test_unscoped_asi(self):self.no('Mạng AS-i hỗ trợ tối đa bao nhiêu trạm tớ?',['15','31','62','127'])
 def test_vision(self):self.no('Mô hình OSI có bao nhiêu lớp?',['4','5','6','7'],desc='Hình 2.16')
 def test_ma(self):self.no('Mô hình OSI có bao nhiêu lớp?',['4','5','6','7'],'multi_answer')
 def test_negative(self):self.no('Mô hình OSI không có bao nhiêu lớp?',['4','5','6','7'])
 def test_combo(self):self.no('Lớp 4 của OSI là lớp gì?',['vận chuyển','Network','Session','tất cả'])
 def test_synonym_duplicate(self):self.no('Lớp 4 của OSI là lớp gì?',['vận chuyển','Transport','Session','Physical'])
 def test_period_formula(self):self.check('Cho v là tốc độ bit, công thức tính chu kỳ bit là?',['v','1/v','2*v','v/2'],'B')
 def test_symbol_duplicate(self):self.no('Cho v là tốc độ bit, công thức tính chu kỳ bit là?',['v^-1','1/v','2*v','v/2'])
 def test_symbol_unknown(self):self.no('Cho v là tốc độ bit, công thức tính chu kỳ bit là?',['sin(v)','1/v','2*v','v/2'])
 def test_symbol_scope(self):self.no('Cho v là vận tốc, công thức tính chu kỳ bit là?',['v','1/v','2*v','v/2'])
 def test_clock_formula(self):self.check('Cho f là tần số nhịp, n là số bit truyền đi mỗi nhịp, công thức tính tốc độ bit v là?',['f/n','n/f','n*f','f+n'],'C')
 def test_period(self):self.check('Một mạng có tốc độ bit là 5 Mbit/s, chu kỳ bit là bao nhiêu?',['1 μs','200 ns','100 ns','2 μs'],'B')
 def test_rate(self):self.check('Một mạng có chu kỳ bit là 250 ns, tốc độ bit là bao nhiêu?',['1 Mbit/s','2 Mbit/s','4 Mbit/s','5 Mbit/s'],'C')
 def test_hd(self):self.check('Một mã dữ liệu có khoảng cách Hamming là 7, phát hiện chắc chắn tối đa bao nhiêu bit lỗi?',['4','5','6','7'],'C')
 def test_beb(self):self.check('Sau 8 lần xung đột liên tiếp trong Ethernet CSMA/CD, số khe thời gian chờ tối đa là bao nhiêu?',['63','127','255','511'],'C')
 def test_beb_cap(self):self.check('Sau 13 lần xung đột liên tiếp trong Ethernet CSMA/CD, số khe thời gian chờ tối đa là bao nhiêu?',['1023','8191','4095','511'],'A')
 def test_beb_abort(self):self.no('Sau 16 lần xung đột liên tiếp trong Ethernet CSMA/CD, số khe thời gian chờ tối đa là bao nhiêu?',['1023','8191','4095','511'])
 def test_asi(self):self.check('Mạng AS-i cơ bản có 19 trạm tớ, số thiết bị tối đa là bao nhiêu?',['38','57','76','95'],'C')
 def test_asi_domain(self):self.no('Mạng AS-i cơ bản có 32 trạm tớ, số thiết bị tối đa là bao nhiêu?',['64','96','128','160'])
 def test_parser(self):
  for raw in ['[Một đáp án] Mô hình OSI có bao nhiêu lớp? A. 4 B. 5 C. 6 D. 7','[Một đáp án] Mô hình OSI có bao nhiêu lớp?\nA. 4\nB. 5\nC. 6\nD. 7']:
   x,_=parse_raw(raw);self.assertEqual(o.expansion(x).get('answer'),'D')
 def test_type_header(self):self.check('(Chọn 1 đáp án) Mô hình OSI có bao nhiêu tầng?',['4','5','6','7'],'D')
 def test_osi_source_clause(self):self.check('Theo mô hình quy chiếu ISO/OSI, dịch vụ của hệ thống truyền thông được phân thành bao nhiêu lớp?',['5','7','8','9'],'B')
 def test_hamming_paraphrase(self):self.check('Khoảng cách Hamming (HD) của phương pháp parity 2 chiều luôn bằng bao nhiêu?',['1','2','3','4'],'D')
 def test_formula_paraphrase(self):self.check('Chu kỳ bit được biểu diễn như thế nào theo tốc độ bit v?',['TB = 1/v','TB = v²','TB = √v','TB = v/2'],'A')
 def test_natural_rate(self):self.check('Một kênh truyền số hoạt động với tốc độ 2 Mbit/s. Mỗi bit kéo dài bao lâu?',['250 ns','500 ns','1 μs','2 μs'],'B')
 def test_hook(self):
  for mode in o.MODES:subprocess.run([sys.executable,'-c','import v214_overlay as o,sys;o.install(sys.argv[1])',mode],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':unittest.main(verbosity=2)
