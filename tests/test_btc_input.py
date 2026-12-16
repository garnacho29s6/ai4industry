"""BTC clipboard syntax and API checks. Synthetic data, no benchmark or GPU."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
for p in ('overlay','image_app'):sys.path.insert(0,str(ROOT/p))
import sample_parser as sp
from compat51 import make_view

OPTIONS='\nA. 10BASE-T\nB. 10BASE2\nC. 10BASE5\nD. 100BASE-TX'
STEM='Từ nào chứa ký hiệu (N)-PDU và số 2×10⁸?'

def raw(head='Câu hỏi: ',stem=STEM,opts=OPTIONS,sep='\nĐáp án:'):
    return head+stem+sep+opts

class Parser(unittest.TestCase):
    def test_types(self):
        groups={
          'single_choice':['Câu hỏi: ','','(Chọn 1 đáp án) ','[Một đáp án] ','Câu hỏi [Chọn một phương án]: ','Câu 7. (Chọn 1 đáp án)\n','(single_choice) Câu hỏi: '],
          'multi_answer':['[Chọn nhiều đáp án] Câu hỏi: ','Câu hỏi: (Chọn nhiều đáp án) ','Câu hỏi (Nhiều đáp án): ','{Chọn nhiều phương án}\nCâu hỏi: ','【Nhiều lựa chọn】\n','<multi-answer> ','Chọn nhiều đáp án: ','Chọn nhiều đáp án\n','Loại câu hỏi: Chọn nhiều đáp án\nCâu hỏi: ','Câu hỏi:\n[Chọn nhiều đáp án]\n','[Loại câu hỏi: Chọn nhiều đáp án] '],
          'true_false':['[Đúng/Sai] ','Câu hỏi: (Đúng / sai) ','（Đúng hoặc sai）','[true_false] Câu hỏi: '],
        }
        for kind,heads in groups.items():
            for head in heads:
                with self.subTest(head=head):
                    opts='\nA. Đúng\nB. Sai' if kind=='true_false' else OPTIONS
                    q=raw(head,opts=opts);item=sp.split_sample(q)
                    self.assertEqual(item[0][1],kind);self.assertEqual(item[1],STEM)
                    self.assertEqual(make_view(q),(q,None,'explicit'))
                    self.assertEqual(sp.canonical_question(q)['question_type'],kind)
    def test_btc_official_formats_and_variants(self):
        ma='Những hệ thống nào sau đây thuộc nhóm bus trường hoặc bus cảm biến/chấp hành được sử dụng rộng rãi?'
        options='\nA. PROFIBUS, INTERBUS, CAN\nB. Foundation Fieldbus, DeviceNet, AS-i\nC. Modbus, ControlNet, WorldFIP\nD. ATM, FDDI, IPX/SPX'
        tf='Mạng truyền thông công nghiệp sử dụng kỹ thuật truyền thông số và truyền bit nối tiếp để ghép nối các thiết bị công nghiệp.'
        for prefix in ('Câu hỏi (có nhiều đáp án đúng): ', '1. MCQ\nCâu hỏi (có nhiều đáp án đúng): ', 'CÂU HỎI [ CÓ   NHIỀU ĐÁP ÁN ĐÚNG ]： ', 'câu hỏi: 【có nhiều phương án đúng】 ', '(Có thể chọn nhiều lựa chọn đúng) Câu hỏi: ', 'MCQ\nCâu hỏi có nhiều đáp án đúng: ', 'Cau hoi (co nhieu dap an dung): ', 'Câu hỏi {chọn tất cả các đáp án đúng}: ', 'Câu hỏi （được chọn nhiều phương án）: ', 'Câu hỏi [NHIỀU ĐÁP ÁN]: '):
            with self.subTest(prefix=prefix):
                q=prefix+ma+'\nĐÁP ÁN：'+options
                d=sp.canonical_question(q)
                self.assertEqual(d['question_type'],'multi_answer');self.assertEqual(d['question'],ma);self.assertEqual(d['options']['B'],'Foundation Fieldbus, DeviceNet, AS-i')
        for prefix in ('Câu hỏi (đúng hay sai?): ', '2. T/F\nCâu hỏi (đúng hay sai?): ', 'CÂU HỎI [ĐÚNG HAY SAI ?]： ', 'Câu hỏi: (Đúng hoặc sai) ', '【TRUE/FALSE】 ', '[T/F] ', 'T/F\nCâu hỏi: ', 'Câu hỏi đúng hay sai?: ', 'Cau hoi (dung hay sai?): ', 'Câu hỏi （đúng / sai）: '):
            with self.subTest(prefix=prefix):
                q=prefix+tf;d=sp.canonical_question(q)
                self.assertEqual(d,{'question_type':'true_false','question':tf,'options':{'A':'Đúng','B':'Sai'}})
                self.assertEqual(make_view(q),(q,None,'explicit'))
        self.assertEqual(sp.canonical_question('1. MCQ\n'+raw())['question_type'],'single_choice')
        for q in ('Câu hỏi: '+tf, 'Câu hỏi (có nhiều đáp án đúng): '+tf, 'Câu hỏi (đúng hay sai?): '+tf+'\nĐáp án:\nA. Đúng', 'Câu hỏi (đúng hay sai?): '+tf+'\n2. T/F\nCâu hỏi (đúng hay sai?): '+tf, 'MCQ\nCâu hỏi (đúng hay sai?): '+tf, 'Câu hỏi (có 2 đáp án đúng): '+ma+'\nĐáp án:'+options):
            with self.subTest(q=q),self.assertRaises(ValueError):sp.split_sample(q)

    def test_preserve_and_sort(self):
        r='Câu hỏi: A. Graham Bell và (N)-PDU?\nGiá trị 2 × 10⁸, -1,25, µs.\nĐáp án:\nA. dòng A\n   tiếp theo\nC) nội dung C\n[B] nội dung B\nD: nội dung D'
        k,s,o=sp.split_sample(r)
        self.assertEqual(s,'A. Graham Bell và (N)-PDU?\nGiá trị 2 × 10⁸, -1,25, µs.')
        self.assertEqual(list(o),list('ABCD'))
        self.assertEqual(o,{'A':'dòng A\n   tiếp theo','B':'nội dung B','C':'nội dung C','D':'nội dung D'})
        self.assertEqual(sp.split_sample(raw(stem='[TCP] là gì?'))[1],'[TCP] là gì?')
        self.assertEqual(sp.split_sample(raw(stem='Tìm giá trị (chọn nhiều đáp án) trong biểu thức?'))[0][1],'single_choice')
        self.assertEqual(sp.split_sample(raw(sep=''))[1],STEM)
        self.assertEqual(sp.split_sample(raw().replace('\n','\r\n'))[1],STEM)
        self.assertEqual(sp.split_sample(raw(sep='\nĐáp án: ').replace('Đáp án: \nA.','Đáp án: A.'))[2]['A'],'10BASE-T')
    def test_bad(self):
        for q in [raw(opts='\nA. x\nC. y\nD. z'),raw(opts=OPTIONS+'\nA. duplicate'),raw(opts=OPTIONS.replace('D. 100BASE-TX','D. ')),raw('[Chọn 2 đáp án] '),raw('[Chọn nhiều đáp án] (Chọn 1 đáp án) '),raw('[Chọn nhiều đáp án '),raw(opts=OPTIONS+'\nE. extra'),raw(opts=OPTIONS+'\nCâu hỏi: X\nĐáp án:'+OPTIONS),'Câu hỏi: Q?',raw(opts='\nA. x\nB. y')]:
            with self.subTest(q=q),self.assertRaises(ValueError):sp.split_sample(q)
    def test_legacy_and_cache(self):
        for q in sp.regression_prompts():self.assertEqual(sp.split_sample(q),sp._split_legacy_sample(q))
        for q in ['[Đúng/Sai] Một byte gồm 8 bit. A. Đúng B. Sai','sc Test? a, x b, y','ma Test? a, x b, y']:
            self.assertIsNone(sp.split_sample(q))
        q=raw()
        with patch.object(sp,'_split_uncached',wraps=sp._split_uncached) as parse:
            with sp.structured_request(q) as d:
                sp.split_sample(q)[2]['A']='mutated'
                self.assertEqual(sp.split_sample(q)[2]['A'],'10BASE-T');self.assertEqual(d['question'],STEM)
                self.assertEqual(parse.call_count,1)
        self.assertIsNone(sp._BTC_SCOPE.get())
    def test_default_not_inferred_from_stem(self):
        self.assertEqual(sp.split_sample(raw(stem='Những lựa chọn nào phù hợp?'))[0][1],'single_choice')

class API(unittest.TestCase):
    def test_api_one_request(self):
        from service import create_app
        from fastapi.testclient import TestClient
        class Fake:
            calls=[]
            def solve(self,r):
                self.calls.append(r)
                assert sp.split_sample(r)[0][1]=='multi_answer'
                return {'valid':True,'answer':'A,C','canonical_answer':'A,C'}
        svc=Fake();q=raw('[Chọn nhiều đáp án] ')
        with TestClient(create_app(svc)) as c:
            with patch.object(sp,'_split_uncached',wraps=sp._split_uncached) as parser:
                r=c.post('/api/text',json={'raw':q});self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(parser.call_count,1)
            self.assertEqual(svc.calls,[q]);self.assertEqual(r.json()['parsed']['question_type'],'multi_answer')
            self.assertEqual(r.json()['parsed']['options']['C'],'10BASE5')
            self.assertEqual(c.post('/api/parse',json={'raw':q}).json()['question'],STEM)
            self.assertEqual(c.post('/api/text',json={'raw':'Câu hỏi: Q?\nA. X'}).status_code,422)
            self.assertEqual(len(svc.calls),1)

    def test_binary_without_options(self):
        from service import create_app
        from fastapi.testclient import TestClient
        class Fake:
            calls=[]
            def solve(self,r):
                self.calls.append(r)
                assert sp.split_sample(r)[0][1]=='true_false'
                return {'valid':True,'answer':'Đ','canonical_answer':'True'}
        svc=Fake();q='CÂU HỎI [ĐÚNG HAY SAI?]: Một byte có 8 bit.'
        with TestClient(create_app(svc)) as c:
            parsed=c.post('/api/parse',json={'raw':q}).json()
            r=c.post('/api/text',json={'raw':q});self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()['parsed'],parsed);self.assertEqual(parsed['options'],{'A':'Đúng','B':'Sai'});self.assertEqual(svc.calls,[q])

class NativeFixture(unittest.TestCase):
    def test_contract(self):
        # Existing project fixture is synthetic; the actual pinned image is not present.
        import test_reliability_v224 as f
        for q,kind in [(raw(),'single_choice'),(raw('[Chọn nhiều đáp án] '),'multi_answer'),(raw('[Đúng/sai] ',opts='\nA. Đúng\nB. Sai'),'true_false'),('Câu hỏi (đúng hay sai?): Một byte có 8 bit.','true_false'),(raw('Câu hỏi (có nhiều đáp án đúng): '),'multi_answer')]:
            r,p=sp.engine_probe(q);self.assertEqual(r['question_type'],kind);self.assertTrue(p['structured_layout_verified']);self.assertEqual(r['options'],sp.split_sample(q)[2]);self.assertIsNone(p['validation_error'])
        r=sp.checked_predict(f.eng.AI4Industry(),raw('[Chọn nhiều đáp án] '),tii_mode='guard');self.assertEqual((r['selection_min'],r['selection_max']),(2,4))

if __name__=='__main__':unittest.main(verbosity=2)
