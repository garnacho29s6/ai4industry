import sys,unittest,itertools,json,copy,hashlib,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tools'):sys.path.insert(0,str(ROOT/p))
from cases30 import build,gold
from dev30_shadow.integration import RuntimeShadow,canonical
from fullbook.bridge import blocks,runtime_binding
from test_dev31 import raw,tf
from sample_parser import split_sample
from dev30_shadow.proposition32 import clean

# Hand-authored source-led compositional examples. Not an independent holdout.
A='Trong CAN cổ điển, Remote Frame dùng để yêu cầu dữ liệu'
B='Trong Foundation Fieldbus, chỉ Link Master mới có khả năng trở thành LAS'
C='Trong Foundation Fieldbus, Basic Device có khả năng trở thành LAS'
D='Trong OPC theo giáo trình, Automation Interface dựa trên OLE-Automation'
E='Theo IEC 61131-5 trong sách, STATUS cung cấp dữ liệu quá trình'
F='Trong OPC COM theo sách, OPC Group chứa OPC Item'
G='Trong mã Manchester, bit được mã hóa bằng chuyển mức ở giữa chu kỳ bit'
H='Khi truyền CRC16 Modbus RTU trên dây byte thấp đi trước byte cao'
CASES=[(tf(A+'; đồng thời '+B),'A'),(tf(A+', còn '+C),'B'),(tf('('+C+') hoặc ('+D+')'),'A'),(tf('Không đúng rằng ('+A+'; đồng thời '+E+')'),'A'),(tf('('+A+'; đồng thời '+B+') hoặc ('+C+'; đồng thời '+E+')'),'A'),(tf('Không đúng rằng (('+A+') hoặc ('+C+'))'),'B'),(tf(F+'; đồng thời '+G),'A'),(tf(H+'; đồng thời '+D),'A'),(tf('Không đúng rằng không đúng rằng '+E),'B'),(raw('Những mệnh đề nào đúng?',[A,C,D,E],'multi_answer'),'AC'),(raw('Các nhận định nào sai?',[A,C,D,E],'multi_answer'),'BD'),(raw('Nhận định nào là đúng?',[C,E,F,'Không đúng rằng '+B]),'C'),(raw('Trong phương pháp parity một chiều, những nhận định nào sai khi xét bit bị đảo?',['1 bit bị đảo chắc chắn được phát hiện','2 bit bị đảo chắc chắn được phát hiện','3 bit bị đảo không được phát hiện','Có thể bỏ sót lỗi số bit chẵn'],'multi_answer'),'BC'),(tf('Trong mạng CAN, tốc độ truyền phải thống nhất và cố định toàn mạng; đồng thời trong CAN cổ điển, Data Frame và Remote Frame có cả dạng chuẩn và mở rộng'),'A')]
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.old,cls.proof,cls.full=build();cls.tmp=tempfile.TemporaryDirectory();rt=Path(cls.tmp.name);p=rt/'D1_draft/blocks.jsonl';p.parent.mkdir();p.write_text(''.join(json.dumps(dict(b,id=i),ensure_ascii=False)+'\n' for i,b in blocks().items()));(rt/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}));cls.bind=runtime_binding(str(rt));cls.s=RuntimeShadow(cls.bind,True,True);cls.p=cls.s.prop
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def check(self,q,g,pool=None,binding=None):
    r=self.p.evaluate(q,self.bind if binding is None else binding,pool=pool,budget_ms=200);(_,kind),_,opts=split_sample(q);self.assertEqual(canonical(r['candidate'],kind,opts),g,(q,r));self.assertFalse(r['automatic_answer_allowed']);self.assertEqual(r['model_calls'],0);return r
 def test_surfaces(self):
    n=0
    for s,e in self.p.surfaces.items():
        self.check(tf(s),'A' if e[2] else 'B');self.check(tf('Không đúng rằng '+s),'B' if e[2] else 'A');n+=2
    print('surface + negation',n)
 def test_compositions(self):
    for q,g in CASES:self.check(q,g)
    print('compositions',len(CASES))
 def test_truth_table(self):
    n=0
    for a,b in itertools.product((A,C),repeat=2):
        if a==b:continue
        for op in ('; đồng thời ','; hoặc '):
            truth=(a==A and b==A) if 'đồng thời' in op else (a==A or b==A)
            q='('+a+')'+op+'('+b+')';self.check(tf(q),'A' if truth else 'B');self.check(tf('Không đúng rằng ('+q+')'),'B' if truth else 'A');n+=2
    for a,b in [(A,B),(C,E)]:
        for op in ('; đồng thời ','; hoặc '):
            truth=a==A;self.check(tf('('+a+')'+op+'('+b+')'),'A' if truth else 'B');n+=1
    print('truth table',n)
 def test_permutations(self):
    n=0
    for q,g in CASES:
        (_,kind),stem,opts=split_sample(q)
        if kind=='true_false':continue
        for perm in itertools.permutations(opts):
            v=''.join(k for k,old in zip('ABCD',perm) if old in g);self.check(raw(stem,[opts[k] for k in perm],kind),v);n+=1
    print('option permutations',n)
 def test_source_pool(self):
    n=0
    for q,g in CASES:
        r=self.check(q,g);ids=set(r['proof_ids']);self.check(q,g,pool=ids);self.check(q,None,pool=[]);n+=1
        # every required ID must be retrieved explicitly, unless same-block
        # provenance supplies it; remove all cards on that block instead.
        for block in {p['block'] for v in r['checks'].values() for p in v['evidence'] if 'block' in p}:
            bad=dict(self.bind,matched_blocks=set(self.bind['matched_blocks'])-{block});self.check(q,None,binding=bad)
            bad=dict(self.bind,mismatched_blocks={block});self.check(q,None,binding=bad);n+=2
    print('missing source/pool',n)
 def test_adversarial(self):
    bad=[tf(A+'; hoặc CAN FD có độ dài 64 byte'),tf(C+'; đồng thời giao thức không rõ'),tf(A+'; đồng thời '+B+'; hoặc '+C),tf('Không đúng rằng '+A+'; đồng thời '+B),tf(A+' và luôn đúng với mọi giao thức'),tf(A+'; đồng thời '+A),tf('('+A+'; đồng thời '+B),tf('Trong CAN FD, Remote Frame dùng để yêu cầu dữ liệu'),tf('Trong OPC COM, OPC Item chứa OPC Server'),tf('Trong cấu hình RS-485 bất kỳ, phải đặt trở đầu cuối ở hai đầu'),tf('TDMA luôn có khoảng dự trữ cho dữ liệu bất thường'),raw('Các nhận định nào đúng?',[A,A.lower(),C,E],'multi_answer'),raw('Các nhận định nào đúng?',[A,'Trong CAN cổ điển, trạm có thể yêu cầu dữ liệu bằng khung Remote Frame',C,E],'multi_answer'),raw('Các nhận định nào đúng?',[A,C,'Không đúng rằng '+A,E],'multi_answer'),raw('Các nhận định nào đúng trong Ethernet?',[A,B,C,E],'multi_answer'),raw('Với phương pháp bit chẵn lẻ một chiều, nhận định nào đúng khi xét các bit bị đảo?',['Bốn bit lỗi chắc chắn được phát hiện','Một bit lỗi chắc chắn được phát hiện'],'single_choice')]
    for q in bad:self.check(q,None)
    self.check(tf(A),None,pool=['bad']);self.check(tf(A),None,pool=['relationships:edge_rule_042']);self.assertIsNone(self.p.evaluate(tf(A),self.bind,budget_ms=0)['candidate']);print('adversarial',len(bad)+3)
 def test_runtime_regression(self):
    for c in self.proof:
        r=self.s.inspect(c['raw']);self.assertEqual(r['candidate'],gold(c),c['id']);self.assertFalse(r['automatic_answer_allowed']);self.assertTrue(set(c['records'])<=set(r['proof_ids']) if gold(c) is not None else True)
    count=0;diagnostics=[]
    for c in self.old:
        r=self.s.inspect(c['raw']);self.assertIn(r['candidate'],(None,gold(c)),c['id']);count+=r['candidate'] is not None;diagnostics.append((c['id'],r['candidate'],r.get('reason'),round(r['latency_ms'],2),r.get('r2p',{}).get('reason')))
    self.assertGreaterEqual(count,9,diagnostics);print('historical candidate coverage',count)
 def test_isolation_and_flags(self):
    off=RuntimeShadow(self.bind,True,False);self.assertFalse(off.info['prop32_enabled']);self.assertIsNone(off.inspect(CASES[0][0])['candidate']);b={'valid':True,'canonical_answer':False,'answer':'S','route':'R1'};prev=copy.deepcopy(b);r=self.s.inspect(CASES[0][0],b);self.assertEqual(r['candidate'],'A');self.assertEqual(b,prev);self.assertFalse(r['automatic_answer_allowed']);self.assertIsNone(self.s.inspect(CASES[0][0],dict(b,visual_tokens=1))['candidate'])
if __name__=='__main__':unittest.main(verbosity=2)
