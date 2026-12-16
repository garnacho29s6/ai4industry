import sys,unittest,copy,itertools,hashlib,json,tempfile,os,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tools'):sys.path.insert(0,str(ROOT/p))
from cases30 import build,gold
from fullbook.bridge import blocks,runtime_binding
from dev30_shadow.integration import RuntimeShadow,canonical
from dev30_shadow.retrieval31 import compile_question
from sample_parser import split_sample

def raw(stem,opts,kind='single_choice'):
    labels={'single_choice':'Chọn 1 đáp án','multi_answer':'Chọn nhiều đáp án','true_false':'Đúng/sai'}
    return 'Câu 1. ('+labels[kind]+')\n'+stem+'\n'+'\n'.join(k+'. '+v for k,v in zip('ABCDEF',opts))
def tf(stem):return raw(stem,['Đúng','Sai'],'true_false')
# Source-led paraphrases, not independent holdout. No fixture ID is passed to planner.
PROBES=[
 (tf('Với cơ chế chủ/tớ, trạm tớ chỉ được phép phát tín hiệu khi có yêu cầu từ trạm chủ.'),'A'),
 (tf('Trong phương pháp chủ/tớ, trạm tớ có thể tự gửi tín hiệu không cần yêu cầu từ trạm chủ.'),'B'),
 (tf('Mã Manchester, giá trị bit được mã hóa bằng sườn xung ở giữa chu kỳ bit.'),'A'),
 (tf('Với mã Manchester, bit không được biểu diễn bằng chuyển mức ở giữa chu kỳ bit.'),'B'),
 (tf('Trong CAN cổ điển, identifier của bản tin không chỉ ra địa chỉ đích của bản tin.'),'A'),
 (tf('Trong CAN, mã định danh của bản tin biểu diễn địa chỉ đích của bản tin.'),'B'),
 (tf('Trong Foundation Fieldbus, mỗi thiết bị chỉ có một khối tài nguyên duy nhất và khối này không liên kết với các khối khác.'),'A'),
 (tf('Trong Foundation Fieldbus, mỗi thiết bị có một khối tài nguyên duy nhất và khối này có liên kết với các khối khác.'),'B'),
 (raw('Với cấu hình RS-485 sử dụng hai dây tín hiệu theo giáo trình, chế độ truyền nào được phép?',['Đơn công','Bán song công','Song công toàn phần']),'B'),
 (raw('Khi truyền mã CRC16 của Modbus RTU trên dây, thứ tự hai byte là gì?',['Byte cao đi trước byte thấp','Byte thấp đi trước byte cao','Hai byte được truyền đồng thời']),'B'),
 (raw('Với mạng Modbus chuẩn, những nhận định nào về hai chế độ truyền ASCII và RTU là đúng?',['ASCII mã hóa một byte dữ liệu thành hai ký tự ASCII hex','RTU mã hóa một byte bằng hai ký tự 8 bit dữ liệu','Các thiết bị trong cùng mạng phải sử dụng chế độ truyền thống nhất'],'multi_answer'),'AC'),
 (raw('Trong cơ chế TDMA, những nhận định nào sai?',['Mỗi trạm không được phân khe thời gian truy nhập nhất định','Các trạm có thể trao đổi thông tin trực tiếp trong khe được phép','Các trạm không thể trao đổi thông tin trực tiếp trong khe được phép'],'multi_answer'),'AC'),
]
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.old,cls.proof,cls.full=build();cls.tmp=tempfile.TemporaryDirectory();rt=Path(cls.tmp.name);p=rt/'D1_draft/blocks.jsonl';p.parent.mkdir();p.write_text(''.join(json.dumps(dict(b,id=i),ensure_ascii=False)+'\n' for i,b in blocks().items()));(rt/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}));cls.bind=runtime_binding(str(rt));cls.s=RuntimeShadow(cls.bind,True);cls.r=cls.s.r2p
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def candidate(self,q,pool=None,binding=None):
    r=self.r.evaluate(q,self.bind if binding is None else binding,pool=pool,budget_ms=200);(_,kind),_,opts=split_sample(q);return canonical(r['candidate'],kind,opts),r
 def test_source_paraphrases(self):
    for q,g in PROBES:
        with self.subTest(q=q):self.assertEqual(self.candidate(q)[0],g)
 def test_regression_all(self):
    for c in self.proof:
        r=self.s.inspect(c['raw']);g=gold(c);self.assertEqual(r['candidate'],g,c['id']);self.assertFalse(r['automatic_answer_allowed'])
        if g is not None:self.assertTrue(set(c['records'])<=set(r['proof_ids']))
 def test_legacy(self):
    rs=[(c,self.s.inspect(c['raw'])) for c in self.old];ok=[c['id'] for c,r in rs if r['candidate'] is not None and r['candidate']==gold(c)];self.assertGreaterEqual(len(ok),8,[(c['id'],r['candidate'],r.get('reason'),round(r['latency_ms'],2),r.get('r2p',{}).get('reason')) for c,r in rs]);self.assertFalse([c['id'] for c,r in rs if r['candidate'] is not None and r['candidate']!=gold(c)])
 def test_permutation(self):
    n=0
    for q,g in PROBES:
        (_,kind),stem,opts=split_sample(q)
        if kind=='true_false':continue
        for keys in itertools.permutations(opts):
            x=raw(stem,[opts[k] for k in keys],kind);want=''.join(k for k,v in zip('ABCD',keys) if v in g);self.assertEqual(self.candidate(x)[0],want);n+=1
    print('R2P permutations',n)
 def test_missing_pool_and_binding(self):
    n=0
    for q,g in PROBES:
        _,r=self.candidate(q);self.assertEqual(self.candidate(q,pool=[])[0],None);n+=1
        for c in r['checks'].values():
            b=c['block'];bad=dict(self.bind,matched_blocks=set(self.bind['matched_blocks'])-{b});self.assertIsNone(self.candidate(q,binding=bad)[0]);bad=dict(self.bind,mismatched_blocks={b});self.assertIsNone(self.candidate(q,binding=bad)[0]);n+=2
    print('R2P source/pool rejections',n)
 def test_adversarial_language(self):
    n=0
    for q,g in PROBES:
        (_,kind),stem,opts=split_sample(q)
        for suffix in [' và luôn đúng với mọi chuẩn mới',' hoặc Ethernet',' trong cấu hình chưa xác định']:
            x=raw(stem.rstrip('.?')+suffix,list(opts.values()),kind);self.assertIsNone(self.candidate(x)[0]);n+=1
        if kind!='true_false':
            v=list(opts.values());v[0]+=' và địa chỉ IP';self.assertIsNone(self.candidate(raw(stem,v,kind))[0]);n+=1
    print('R2P adversarial',n)
 def test_duplicates_and_budget(self):
    q=raw('Với cấu hình RS-485 sử dụng hai dây tín hiệu theo giáo trình, chế độ truyền nào được phép?',['Đơn công','Bán song công','Half-duplex']);self.assertIsNone(self.candidate(q)[0]);self.assertIsNone(self.r.evaluate(PROBES[0][0],self.bind,budget_ms=0)['candidate'])
    self.assertIsNone(self.candidate(PROBES[0][0],pool=['invented'])[0]);self.assertIsNone(self.candidate(PROBES[0][0],pool=['source_blocks:b00347']*2)[0])
 def test_visual_guard_and_isolation(self):
    b={'valid':True,'canonical_answer':'B','answer':'B','route':'R1'};before=copy.deepcopy(b);r=self.s.inspect(PROBES[0][0],b);self.assertEqual(r['candidate'],'A');self.assertEqual(b,before);self.assertFalse(r['automatic_answer_allowed']);self.assertIsNone(self.s.inspect(PROBES[0][0],dict(b,visual_tokens=1))['candidate'])
 def test_schema_table_rewrites(self):
    n=0;swaps=0;rejects=0
    for c in self.proof:
        if c['suite'] not in ('v298','v299'):continue
        (_,kind),stem,opts=split_sample(c['raw']);m=re.fullmatch(r'Theo bảng (\d+\.\d+), với ([^,]+), (giá trị|nguyên văn) nào đúng của (.+)\?',stem,re.I)
        if not m:continue
        tab,ent,word,attr=m.groups();target=f'Trong Bảng {tab} của giáo trình, đối với {ent}, '+(f'{attr} được ghi là bao nhiêu?' if word=='giá trị' else f'nội dung nguyên văn của {attr} là gì?')
        q=raw(target,list(opts.values()));self.assertEqual(self.candidate(q)[0],gold(c),c['id']);n+=1
        self.assertEqual(self.candidate(raw(target,list(opts.values())[::-1]))[0],'B',c['id']);swaps+=1
        if '(' in ent:
            bad=target.replace(ent,ent.split(' (')[0]);self.assertIsNone(self.candidate(raw(bad,list(opts.values())))[0],c['id']);rejects+=1
        self.assertIsNone(self.candidate(q,pool=[])[0]);rejects+=1
    self.assertEqual(n,136);print('R2P schema tables',n,'swaps',swaps,'rejections',rejects)
 def test_ir_no_retrieval_vote(self):
    q,g=PROBES[0];_,r=self.candidate(q);p=['relationships:'+self.r.rows['slave_request'][0]];self.assertEqual(self.candidate(q,pool=p)[0],g);self.assertIsNone(self.candidate(q,pool=['relationships:edge_rule_013'])[0]);self.assertEqual(self.candidate(q,pool=['source_blocks:b00347'])[0],g)
if __name__=='__main__':unittest.main(verbosity=2)
