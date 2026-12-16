import json,unittest
from pathlib import Path
from planner import evaluate
from policies import policy, ranked
from ontology import verify_link,signature
from fullbook.bridge import blocks
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.adaptive_semantic import split_numeric
from sample_parser import split_sample
from replay import read_cases

CASES=read_cases();C={c['id']:c for c in CASES};E=Engine();B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
# New source-led metamorphic surfaces, not independent test-set evidence.
FAMILIES=[
 ('dev29-p01',['Trở kháng tại ngõ ra','Trở kháng ở bên gửi','Trở kháng của bộ phát'],['Trở kháng ngõ vào ngõ ra','Trở kháng cáp phía phát','Trở kháng mạch phát nối đất','Trở kháng không xác định','Trở kháng của đầu ra bộ lọc','Trở kháng phía phát hoặc phía thu']),
 ('dev29-p04',['Trở kháng tại ngõ vào','Trở kháng ở bên thu','Trở kháng của bộ nhận'],['Trở kháng bên nhận đầu ra','Trở kháng dây dẫn bên nhận','Trở kháng bộ nhận nối đất','Trở kháng ở cả hai phía','Trở kháng đầu vào của bộ phát','Trở kháng bên nhận và bên phát']),
 ('dev29-p07',['Giá trị hiệu điện thế chế độ chung','Điện thế đồng pha','Mức hiệu điện thế chế độ chung'],['Hiệu điện thế vi sai','Mức điện áp chế độ chung đầu ra','Điện áp cấp nguồn','Mức điện áp đồng pha cực đại đầu ra','Điện áp đồng pha của dây dẫn','Điện áp đồng pha hoặc vi sai']),
 ('dev29-p10',['Số bit của trường định danh','Bề rộng của định danh','Chiều rộng của trường định danh'],['Bề rộng vùng định danh và CRC','Số bit định danh cộng dữ liệu','Số bit mã kiểm tra định danh','Chiều rộng định danh mở rộng','Độ dài phần đầu của định danh','Số bit không thuộc định danh']),
 ('dev29-p13',['Chiều dài của sợi cáp','Độ dài tuyến cáp','Chiều dài của đường cáp'],['Chiều dài vỏ cáp','Độ dài lõi cáp','Độ rộng của cáp','Tiết diện cáp','Chiều dài cáp cộng dây nối','Độ dài lớp cách điện cáp']),
 ('dev29-p15',['Chiều dài phân đoạn mạng','Độ dài của phân đoạn mạng','Độ dài đoạn mạng'],['Chiều dài lớp vỏ cáp đoạn mạng','Độ dài từng dây trong đoạn mạng','Số lượng đoạn mạng','Chiều dài đoạn mạng cộng bộ lặp','Độ dài đoạn mạng kế tiếp không xác định','Chiều dài hai đoạn mạng']),
]
def run(raw,binding=B,budget=4.5):
    return evaluate(raw,binding,E,policy('verified',{}),'verified',budget)
def mutate(c,phrase,swap=False,negative=False):
    (_,kind),stem,opts=split_sample(c['raw']);vals=[]
    for v in opts.values():
        prop=split_numeric(v)[0]
        vals.append(phrase+v[len(prop):])
    if swap:vals.reverse()
    if negative:stem=stem.replace('ĐÚNG','SAI')
    return 'Câu 1. (Chọn 1 đáp án)\n'+stem+'\nA. '+vals[0]+'\nB. '+vals[1]

class Tests(unittest.TestCase):
    def test_known_58(self):
        for c in CASES:
            r=run(c['raw']);self.assertEqual(r['candidate'],c['answer'],(c['id'],r));self.assertFalse(r['automatic_answer_allowed']);self.assertFalse(r['live_inference']);self.assertNotIn('error',r)
            if c.get('expected_attribute'):
                self.assertTrue(all(x['attribute']==c['expected_attribute'] for x in r['selected_interpretation'].values()));self.assertTrue(all(r['selected_evidence_routes'].values()))
    def test_positive_permutation_polarity(self):
        n=0
        for cid,pos,neg in FAMILIES:
            c=C[cid]
            for p in pos:
                for swap in (False,True):
                    for negative in (False,True):
                        r=run(mutate(c,p,swap,negative));want=c['answer'] if swap==negative else {'A':'B','B':'A'}[c['answer']]
                        self.assertEqual(r['candidate'],want,(cid,p,swap,negative,r));self.assertTrue(all(x['attribute']==c['expected_attribute'] for x in r['selected_interpretation'].values()));self.assertEqual(r['model_calls'],0);n+=1
        print('NEW_POSITIVE_METAMORPHIC',n)
    def test_negative_compounds(self):
        n=0
        for cid,pos,neg in FAMILIES:
            c=C[cid]
            for p in neg:
                for swap in (False,True):
                    r=run(mutate(c,p,swap));self.assertIsNone(r['candidate'],(cid,p,r));self.assertNotIn('error',r);self.assertTrue(all(v['accepted'] is None for v in r['rankings'].values()));n+=1
        print('NEW_NEGATIVE_METAMORPHIC',n)
    def test_scope_and_source(self):
        for cid,pos,_ in FAMILIES:
            c=C[cid];raw=mutate(c,pos[0]);self.assertIsNone(run(raw,{'matched_blocks':set(),'matched_assets':set()})['candidate']);self.assertIsNone(run(raw,budget=0)['candidate']);self.assertIsNone(run(raw.replace(')?', '; điều kiện không rõ)?'))['candidate'])
    def test_no_approximate_entailment(self):
        self.assertIsNone(verify_link('trở kháng đầu vào đầu ra',{'Trở kháng đầu vào','Trở kháng đầu ra'})['accepted'])
        self.assertIsNone(verify_link('trở kháng phía thu',{'Trở kháng đầu ra'})['accepted'])
        self.assertIsNone(verify_link('đường kính cáp',{'cable length'})['accepted'])
        self.assertIsNone(verify_link('điện áp vi sai',{'common mode voltage'})['accepted'])
        self.assertIsNone(verify_link('mức thế đồng pha',{'Điện áp chế độ chung $V_{CM}$'})['accepted'])
    def test_shortlist_not_proof(self):
        self.assertIsNone(ranked({'good':2.}, {'good'},'bge')['accepted'])
        self.assertIsNone(ranked({'good':4.,'bad':4.},{'good'},'bge')['accepted'])
if __name__=='__main__':unittest.main(verbosity=2)
