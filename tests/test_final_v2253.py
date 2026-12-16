"""CPU tests. Run real pinned FTReady in image or local lightweight parser fixture."""
import os,unittest
if os.getenv('AI4I_FIXTURE')=='1':
    import test_reliability_v224  # existing lightweight native-contract fixture
import sample_parser as sp
import canonical_v2253 as canon
import timing_v2253 as timing
import knowledge_engine as ke
from fractions import Fraction as F

def q(s,opts,kind='single_choice'):
    return {'question':s,'options':dict(zip('ABCD',opts)),'question_type':kind,'description':None}
def time_opts(value,correct):
    vals=[value+100,value+200,value+300,value+400];vals[correct]=value
    return [f'Thời gian phát cả khung là {v} micro giây' for v in vals]
def raw(s,opts,tag='Chọn 1 đáp án'):
    return f'Câu 1. ({tag})\n{s}\n\n'+'\n'.join(f'{k}. {v}' for k,v in zip('ABCD',opts))

class TestFinal(unittest.TestCase):
    def test_parser_clean(self):
        for label in ['A.','a.','A)','A．','A: ']:
            x=sp.canonical_question(f'Câu 1. (Chọn 1 đáp án)\nNội dung\n tiếp theo?\n{label}X\nB. Y\nC. Z\nD. W')
            self.assertEqual(x,{'question':'Nội dung tiếp theo?','question_type':'single_choice','options':dict(zip('ABCD','XYZW'))})
        self.assertEqual(sp.canonical_question('Câu 2. (Đúng/sai)\nMột byte có 8 bit.\nA. Đúng\nB. Sai')['question_type'],'true_false')
        self.assertEqual(sp.canonical_question('Câu 2. (Chọn nhiều đáp án)\nChọn số dương?\nA. 1\nB. -2\nC. 3\nD. -4')['question_type'],'multi_answer')
        self.assertEqual(sp.canonical_question('Câu 1. (Chọn nhiều đáp án)\nMa trận có các phần tử nào?\nA. X\nB. Y')['question'],'Ma trận có các phần tử nào?')
        self.assertEqual(canon.canonical(q('ma ma trận có các phần tử nào?', ['X','Y','Z','W'],'multi_answer'))['question'],'ma trận có các phần tử nào?')
        for bad in ('A. X\nC. Y','A. X\na. Y','A. X\nB. '):
            with self.assertRaises(ValueError):sp.canonical_question('Câu 1. (Chọn 1 đáp án)\nQ?\n'+bad)
    def test_general_timing(self):
        # Independent values, answer permutation, rate and size units.
        for data,over,rate,correct in [(17,3,250,0),(91,5,1000,1),(128,16,500,2),(7,1,125,3),(26,6,2000,0),(52,24,250,3)]:
            value=(data+over)*8000//rate
            for s in [f'Một đường truyền {rate} kbit/s (1 kbit/s = 1000 bit/s) gửi khung chứa {data} byte dữ liệu và {over} byte phụ trợ, không có khoảng nghỉ. Nhận định nào đúng?',f'Khung gồm {data*8} bit dữ liệu và {over*8} bit phụ trợ được truyền với tốc độ {rate} kbit/s. Tính thời gian phát cả khung?']:
                self.assertEqual(timing.candidate(q(s,time_opts(value,correct))).get('answer'),'ABCD'[correct],s)
        s='Khung gồm 16 byte dữ liệu, 3 byte header và 1 byte CRC được truyền với tốc độ 1 Mbit/s. Tính thời gian phát cả khung?'
        self.assertEqual(timing.candidate(q(s,['160 μs','320 μs','16 μs','140 μs'])).get('answer'),'A')
        for length,bits,rate,correct in [(200,80,1000,0),(600,416,250,3),(4800,776,1000,2),(1400,360,1000,1),(2000,128,500,0)]:
            for speed in ['2x10^8','2 × 10^8','2×10⁸','2e8','200000000']:
                s=f'Mạng điểm-điểm dài {length} m, vận tốc lan truyền giả định {speed} m/s, tốc độ bit {rate} kbit/s. Khung {bits} bit; bỏ qua các trễ khác. Tính thời gian từ phát bit đầu tới nhận bit cuối.'
                value=bits*1000//rate+length//200
                self.assertEqual(timing.candidate(q(s,time_opts(value,correct))).get('answer'),'ABCD'[correct],s)
    def test_reject(self):
        s='Khung gồm 16 byte dữ liệu và 4 byte phụ trợ được truyền với tốc độ 1 Mbit/s. Tính thời gian phát cả khung?'
        opts=['160 μs','320 μs','16 μs','140 μs']
        for bad in [s.replace('1 Mbit/s','1 MB/s'),s.replace('1 Mbit/s','0 Mbit/s'),s.replace('4 byte phụ trợ','4 byte phụ trợ và 2 byte header'),s.replace('4 byte phụ trợ','4 byte dữ liệu'),s.replace('Tính thời gian','Không tính thời gian'),s.replace('1 Mbit/s.','1 Mbit/s và chờ 5 μs.'),s.replace('4 byte phụ trợ','4 byte không rõ'),s.replace('1 Mbit/s','1 Mbit/s (1 kbit/s = 1024 bit/s)')]:
            self.assertNotEqual(timing.candidate(q(bad,opts)).get('status'),'solved',bad)
        self.assertNotEqual(timing.candidate(q(s,['160 μs','0,16 ms','16 μs','140 μs'])).get('status'),'solved')
        self.assertNotEqual(timing.candidate(q(s,['161 μs','320 μs','16 μs','140 μs'])).get('status'),'solved')
        self.assertNotEqual(timing.candidate(q(s,opts,'multi_answer')).get('status'),'solved')
    def test_ocr_view(self):
        stem='Một tuyến cáp truyền thông công nghiệp dùng cáp cách điện Polyethylen (ε = 2,3) có chiều dài l = 600 m, tốc độ truyền bit v = 500 kbit/s (mỗi nhịp truyền 1 bit). Tỷ số giữa thời gian lan truyền tín hiệu trên toàn tuyến (TS) và chu kỳ của một bit (TB) bằng bao nhiêu?'
        opts=['1,5 (nghĩa là TS = 3 us và TB = 2 us)','0,5 (nghĩa là TS = 1 us và TB = 2 us)','3,0 (nghĩa là TS = 6 us và TB = 2 us)','0,15 (nghĩa là TS = 0,3 us và TB = 2 us)']
        for stem_ in [stem,stem.replace('và','va').replace('có chiều','có\nchiều').replace('bao nhiêu','bao\nnhiêu')]:
            x=q('sc '+stem_,[o.replace('và','va').replace('nghĩa là','nghia la') for o in opts]);y=canon.solver_view(x)
            self.assertEqual(ke.candidate(y).get('answer'),'A');self.assertTrue(x['question'].startswith('sc '))
        self.assertEqual(canon.matching_text('va chạm, VA, 52 byte, 10BASE5, không, 1,25, -2'), 'va chạm, VA, 52 byte, 10BASE5, không, 1,25, -2')
    @unittest.skipIf(os.getenv('AI4I_FIXTURE')=='1','real FTReady required')
    def test_actual_chain(self):
        # Validate the actual release profile and native scoring, no model loading.
        import v215_overlay,v29_overlay
        from ai4industry import engine
        from ai4industry.scoring import parse
        v215_overlay.install('v215_balanced')
        stem='Một đường truyền 250 kbit/s (1 kbit/s = 1000 bit/s) gửi khung chứa 52 byte dữ liệu và 24 byte phụ trợ, không có khoảng nghỉ. Nhận định nào đúng?'
        cases=[(raw(stem,time_opts(2432,3)),'D'),(raw('Mạng điểm-điểm dài 600 m, vận tốc lan truyền giả định 2x10^8 m/s, tốc độ bit 250 kbit/s. Khung 416 bit; bỏ qua các trễ khác. Tính thời gian từ phát bit đầu tới nhận bit cuối.',['1767 μs','1670 μs','1664 μs','1667 μs']),'D'),(raw('Những hệ thống nào sau đây thuộc nhóm bus trường hoặc bus cảm\nbiến/chấp hành được sử dụng rộng rãi?',['PROFIBUS, INTERBUS, CAN','Foundation Fieldbus, DeviceNet, AS-i','Modbus, ControlNet, WorldFIP','ATM, FDDI, IPX/SPX'],'Chọn nhiều đáp án'),'A,B,C')]
        pe='Một tuyến cáp truyền thông công nghiệp dùng cáp cách điện Polyethylen (ε = 2,3) có\nchiều dài l = 600 m, tốc độ truyền bit v = 500 kbit/s (mỗi nhịp truyền 1 bit). Tỷ số giữa\nthời gian lan truyền tín hiệu trên toàn tuyến (TS) va chu kỳ của một bit (TB) bằng bao\nnhiêu?'
        peopts=['1,5 (nghĩa là TS = 3 us va TB = 2 us)','0,5 (nghia la TS = 1 us va TB = 2 us)','3,0 (nghĩa là TS = 6 us va TB = 2 us)','0,15 (nghĩa là TS = 0,3 us va TB = 2 us)']
        cases.append((raw(pe,peopts),'A'))
        for text,answer in cases:
            record,policy=sp.engine_probe(text);token=sp._scope.set(sp.split_sample(text))
            try:
                record=engine.validate_question(record);result=v29_overlay.candidate(record,formula=True,facts=True,rules=True)
                self.assertEqual(result.get('answer'),answer,result);self.assertIsNotNone(parse(answer,record))
            finally:sp._scope.reset(token)

if __name__=='__main__':unittest.main(verbosity=2)
