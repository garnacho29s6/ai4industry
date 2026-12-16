import unittest,time,statistics,json,random
from fullbook.compiler import text_reasoning as tr,text_semantic as s
from fullbook.bridge import blocks
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset(tr.records('diagram_assets'))}
EMPTY={'matched_blocks':frozenset(),'matched_assets':frozenset()}
def edge(r):return {'op':'edge','id':r['id'],'scope':r['scope'],'conditions':{**{x:'PASS' for x in r['conditions']},**{x:'FAIL' for x in r['exceptions']}}}
def neg(a):return {'op':'not','arg':a}
def probe(stem,opts,kind='single_choice',binding=B):return tr.probe({'question':stem,'options':opts,'question_type':kind},binding,budget_ms=200)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):tr.warmup()
 def test_source_sweep(self):
    rows=[r for r in tr.records('relationships').values() if s._eligible(tr._compact('relationships',r,B,0))];hit=oldhit=0;lat=[];miss=[]
    for r in rows:
        stem=f"Nhận định nào về {r['subject']} trong {r['scope']} phù hợp?";opts={'A':r['object'],'B':'chưa xác định'};t=time.monotonic();p=probe(stem,opts);lat.append((time.monotonic()-t)*1000)
        ok=r['id'] in p.get('checks',{}).get('A',{}).get('evidence_ids',[]);hit+=ok
        oldhit+=any(x['id']==r['id'] for x in tr.retrieve(stem,r['object'],B))
        if not ok:miss.append(r['id'])
    print('DEV21_SOURCE_SWEEP',json.dumps({'eligible':len(rows),'legacy_top4':oldhit,'contrastive_top4':hit,'miss':miss,'p50_ms':statistics.median(lat),'p95_ms':sorted(lat)[int(.95*len(lat))-1],'scope':'source-led retrieval fixture only'}));self.assertGreaterEqual(hit,40)
 def test_anchor_and_visual(self):
    x=probe('Trong CAN cổ điển, phát biểu nào đúng?',{'A':'Remote Frame yêu cầu dữ liệu','B':'Modbus RTU CRC byte thấp trước byte cao'})
    self.assertTrue(x['evidence']);self.assertFalse(any(e['kind']=='relationships' and 'Modbus' in e['data']['subject'] for e in x['evidence']))
    self.assertEqual(probe('Quan sát hình 3.2 về CAN',{'A':'Remote Frame','B':'CRC'})['status'],'abstain')
    self.assertEqual(probe('Theo bảng 999.999 về CAN',{'A':'Remote Frame','B':'CRC'})['status'],'abstain')
    self.assertEqual(probe('Trong CAN cổ điển, phát biểu nào đúng?',{'A':'Remote Frame yêu cầu dữ liệu','B':'CRC'},binding=EMPTY)['status'],'abstain')
 def test_permutation(self):
    stem='CAN có những đặc điểm nào?';opts=['khung chuẩn và khung mở rộng','địa chỉ đích cố định cho từng thông báo','tốc độ truyền thống nhất toàn mạng','giao thức lớp ứng dụng'];rng=random.Random(9)
    p=probe(stem,dict(zip('ABCD',opts)),'multi_answer');expected=tr.context_packet(p,'');self.assertTrue(expected)
    for _ in range(20):
        rng.shuffle(opts);z=probe(stem,dict(zip('ABCD',opts)),'multi_answer');self.assertEqual(tr.context_packet(z,''),expected);self.assertIsNone(z['candidate'])
 def test_logic(self):
    r=tr.records('relationships');a=edge(r['edge_rule_026']);b=edge(r['edge_rule_024']);bad={**a,'scope':'unknown'}
    self.assertEqual(s.claim(a,B)['state'],'PASS');self.assertEqual(s.claim(neg(a),B)['state'],'FAIL');self.assertEqual(s.claim(neg(bad),B)['state'],'UNKNOWN')
    self.assertEqual(s.claim({'op':'and','args':[a,b]},B)['state'],'PASS');self.assertEqual(s.claim({'op':'and','args':[a,bad]},B)['state'],'UNKNOWN');self.assertEqual(s.claim({'op':'or','args':[bad,a]},B)['state'],'PASS')
    self.assertIsNone(s.check_options({'A':a,'B':bad},'single_choice',B)['candidate']);self.assertEqual(s.check_options({'A':a,'B':neg(a)},'single_choice',B,True)['candidate'],'B')
    self.assertEqual(s.check_options({'A':a,'B':b,'C':neg(a)},'multi_answer',B)['candidate'],['A','B']);self.assertIsNone(s.check_options({'A':a,'B':b},'true_false',B)['candidate']);self.assertEqual(s.check_options({'A':a,'B':neg(a)},'true_false',B)['candidate'],'A')
    self.assertEqual(s.claim({**a,'conditions':{}},B)['state'],'UNKNOWN');self.assertEqual(s.claim(a,EMPTY)['state'],'UNKNOWN')
 def test_table(self):
    hit=0
    for r in tr.records('table_cells').values():
        if not isinstance(r['header'],str) or not isinstance(r['row_context'],list):continue
        args=[r[k] for k in ('table_id','row','column','header','row_context')];x=s.table_lookup(*args,B)
        if x['state']!='PASS':continue
        hit+=1;self.assertEqual(x['value'],r['value']);self.assertEqual(s.table_lookup(*args[:3],'wrong header',args[4],B)['state'],'UNKNOWN');self.assertEqual(s.table_lookup(*args,EMPTY)['state'],'UNKNOWN')
    self.assertGreater(hit,500);print('DEV21_TABLE_COORDINATE_SWEEP',hit)
 def test_malformed(self):
    for a in (None,{},[],{'op':'edge','id':[],'scope':{},'conditions':{}},{'op':'and','args':[]},{'op':'eval','code':'anything'}):self.assertEqual(s.claim(a,B)['state'],'UNKNOWN')
if __name__=='__main__':unittest.main(verbosity=2)
