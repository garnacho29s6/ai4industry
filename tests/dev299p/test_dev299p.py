import unittest,copy,time
from unified299p import UnifiedPlanner,identity
from fixtures299p import fixtures,raw,tf,logic_options
from fixtures298 import fixtures as f298,raw as r298
from language299p import EDGES,ATTR
from audit296 import audit
from global296 import catalogue,fingerprint
from hybrid298 import CATALOGUE_SHA
from eval295 import read_challenge,sweep_cases
from replay import read_cases
from fullbook.compiler.universal_reasoner import Engine

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    rows,_,_,cls.inv,cls.kb,cls.b=audit();cls.cards=catalogue(rows);cls.p=UnifiedPlanner(cls.cards);cls.fs=fixtures(cls.p.v);cls.old=f298(cls.p.p.compiler.v)
 def runq(self,q,b=None,**kwargs):
    r=self.p.evaluate(q,self.b if b is None else b,**kwargs);self.assertFalse(r['automatic_answer_allowed']);return r
 def test_facts_reachability(self):
    ids=set();n=0
    for cs,fn in ((self.fs,raw),(self.old,r298)):
      for c in cs:
        r=self.runq(fn(c),{'matched_blocks':c['blocks']});self.assertEqual(r['candidate'],'A',(c,r));self.assertEqual(r['structured_ids'],[c['record']]);self.assertEqual(r['model_calls'],0);ids.update(r['structured_ids']);n+=1
    self.assertEqual(n,176);self.assertEqual(len(ids),166)
    for c in sweep_cases(Engine(self.kb),self.inv):
      r=self.runq(c['raw']);self.assertEqual(r['candidate'],'A',(c,r));self.assertTrue({'facts:'+i for i in c['record_ids']}<=set(r['structured_ids']));actual={p['id'] for rr in r['checks'].values() for p in rr['evidence']};self.assertTrue(set(c['record_ids'])<=actual);ids.update(r['structured_ids'])
    self.assertEqual(ids,{x for x in self.p.index.ids if x.startswith('facts:')});print('P299_FACTS',len(ids))
 def test_previous_cases(self):
    for c in read_cases()+read_challenge():
      r=self.runq(c['raw']);self.assertEqual(r['candidate'],c['answer'],(c,r))
 def test_new_permutations(self):
    n=0
    for c in self.fs:
      for sw,neg in ((False,False),(True,False),(False,True),(True,True)):
        r=self.runq(raw(c,sw,neg));self.assertEqual(r['candidate'],'B' if sw^neg else 'A',(c,r));self.assertEqual(r['structured_ids'],[c['record']]);n+=1
    print('P299_FACT_PERMUTATIONS',n)
 def test_binding_and_pool(self):
    n=0
    for cs,fn in ((self.fs,raw),(self.old,r298)):
      for c in cs:
        q=fn(c);ids=[c['record']];b={'matched_blocks':c['blocks']}
        for kw,bb in [({},{}),({'pool':[]},b),({'pool':ids},dict(b,mismatched_blocks=c['blocks'])),({'budget_ms':0},b),({'pool':['invented']},b)]:
          self.assertIsNone(self.runq(q,bb,**kw)['candidate'],c['id']);n+=1
        self.assertEqual(self.runq(q,b,pool=ids)['candidate'],'A')
    print('P299_REJECTIONS',n)
 def test_semantics(self):
    by={c['record'].split(':')[1]:c for c in self.fs};q=lambda i:raw(by[i]);cases=[
      q('constraint_fact_modbus_address').replace('kể cả broadcast không riêng unicast','chỉ unicast'),
      q('constraint_fact_ethernet_payload').replace('trường độ dài IEEE 802.3 không phải trường kiểu Ethernet II','trường kiểu Ethernet II'),
      q('constraint_fact_ethernet_data_pad').replace('cùng PAD','không PAD'),
      q('constraint_fact_ethernet_beb').replace('10 đến 15','10 đến 16'),
      q('constraint_fact_mbp_current_floor').replace('trong hoạt động bình thường','khi lỗi'),
      q('rs485_term').replace('ví dụ điện trở kết thúc tại hai đầu vật lý mắc song song','mọi cấu hình'),
      q('constraint_fact_ff_payload').replace('không vượt quá 251 byte','251 byte thuộc miền cho phép'),
      q('b00709_r5_c1').replace('tần số ứng với độ suy giảm 1 dB/100 m','băng thông'),
      q('b01441_r1_c2').replace('4.10','4.11'),
      q('b01441_r1_c2').replace('B. 501 m','B. 0,5 km'),
      q('b00709_r3_c1').replace('50 μm','50 MHz'),
      q('constraint_fact_can_payload').replace('8 byte','7 bit'),
      q('constraint_fact_asi_gap').replace('chu kỳ bit','chu kỳ ký tự'),
      q('constraint_fact_modbus_crc_order').replace('byte thấp trước byte cao','thứ tự bất kỳ'),
      q('constraint_fact_mbp_rate').replace('theo giá trị ghi trong giáo trình','tốc độ chính xác tuyệt đối'),
    ]
    for s in cases:self.assertIsNone(self.runq(s)['candidate'],s)
    for i,a,b in [('b01441_r1_c2','500 m','0,5 km'),('b00709_r3_c1','50 μm','0,05 mm'),('constraint_fact_modbus_crc_width','16 bit','2 byte'),('constraint_fact_mbp_rate','31.25 kbit/s','31250 bit/s'),('constraint_fact_ethernet_min_frame','64 byte','512 bit')]:
      s=q(i);self.assertIn(a,s);self.assertEqual(self.runq(s.replace(a,b))['candidate'],'A',s)
    # Alias and count unit consumption; not arbitrary stripping.
    s=q('constraint_fact_mbp_station_count').replace('32','32 trạm');self.assertEqual(self.runq(s)['candidate'],'A');self.assertIsNone(self.runq(s.replace('trạm','bộ lặp'))['candidate'])
    print('P299_SEMANTIC_NEGATIVES',len(cases))
 def test_all_edges(self):
    ids=set();n=0
    for s,*_ in EDGES:
      for ss,expected in ((s,'A'),('Không đúng rằng ('+s+')','B')):
        r=self.runq(tf(ss));self.assertEqual(r['candidate'],expected,(s,r));ids.update(r['structured_ids']);n+=1
      e=self.p.language.edges[s.casefold()][1];r=self.runq(tf(s),{'matched_blocks':set()});self.assertIsNone(r['candidate']);r=self.runq(tf(s),pool=[]);self.assertIsNone(r['candidate'])
    self.assertEqual(len(ids),19);print('P299_LOGIC_ATOMS',n)
 def test_logic_and_or(self):
    a=EDGES[5][0];b=EDGES[9][0];n=lambda s:'Không đúng rằng ('+s+')';AND=lambda x,y:'('+x+' đồng thời '+y+')';OR=lambda x,y:'('+x+' hoặc '+y+')'
    for x,y in ((AND(a,b),'A'),(AND(a,n(b)),'B'),(OR(n(a),b),'A'),(OR(n(a),n(b)),'B'),(n(n(a)),'A'),(AND(OR(a,n(b)),b),'A')):self.assertEqual(self.runq(tf(x))['candidate'],y,x)
    self.assertEqual(self.runq(logic_options([a,n(a)]))['candidate'],'A');self.assertEqual(self.runq(logic_options([a,n(a)],negative=True))['candidate'],'B')
    self.assertEqual(self.runq(logic_options([a,b,n(a)],multi=True))['candidate'],['A','B']);self.assertIsNone(self.runq(logic_options([a,n(a)],multi=True))['candidate'])
    for q in (tf(OR(a,'Quan hệ không có bằng chứng')),tf('('+a+' đồng thời '+b+' hoặc '+a+')'),logic_options([AND(a,b),AND(b,a)]),logic_options([a,n(n(a))]),tf(a.replace('hai ký tự','ba ký tự')),tf(a).replace('A. Đúng','A. Sai'),tf(a).replace('Đúng/sai','Chọn 1 đáp án')):self.assertIsNone(self.runq(q)['candidate'],q)
    ea=self.p.language.edges[a.casefold()][1];eb=self.p.language.edges[b.casefold()][1];self.assertIsNone(self.runq(tf(OR(a,b)),{'matched_blocks':ea['source']['block_ids']})['candidate'])
    self.assertIsNone(self.runq(tf(OR(a,b)),self.b|{'mismatched_blocks':set(eb['source']['block_ids'])})['candidate'])
 def test_neural_optional_navigation(self):
    seen=[];calls=[];q=raw(self.fs[0]);dummy=lambda s:(seen.append(s) or [])
    self.assertEqual(self.runq(q,retrieval=True,dense_fn=dummy)['candidate'],'A');self.assertFalse(seen)
    bad=q.replace('đường kính trong','không rõ thông số');self.assertIsNone(self.runq(bad,retrieval=True,dense_fn=dummy)['candidate']);self.assertFalse(seen)
    stem='Giải thích ý nghĩa của định danh CAN trong mạng công nghiệp?';unknown=f'Câu 1. (Chọn 1 đáp án)\n{stem}\nA. 11 bit\nB. 29 bit';rid=self.cards[-1]['id']
    r=self.runq(unknown,retrieval=True,dense_fn=lambda s:(seen.append(s) or [(rid,1.0)]),bge_fn=lambda s,cs:(calls.append(s) or [(c['id'],float(i)) for i,c in enumerate(cs)]));self.assertIsNone(r['candidate']);self.assertEqual(seen,[stem]);self.assertLessEqual(len(calls),1);self.assertEqual(r['model_calls'],1+len(calls));self.assertLessEqual(len(r['navigation']['pool']),106);self.assertTrue(set(r['navigation']['original_pool'])<=set(r['navigation']['pool']));self.assertNotIn('11 bit',seen[0])
 def test_metadata_identity(self):
    old=self.cards;new=self.p.metadata_cards;self.assertEqual(fingerprint(old),CATALOGUE_SHA);self.assertNotEqual(fingerprint(new),CATALOGUE_SHA);self.assertEqual([x['id'] for x in old],[x['id'] for x in new]);self.assertEqual(sum(a!=b for a,b in zip(old,new)),232)
    for a,b in zip(old,new):self.assertEqual({k:v for k,v in a.items() if k!='text'},{k:v for k,v in b.items() if k!='text'})
    self.assertTrue(all(x['automatic_answer_allowed'] is False for x in new))
if __name__=='__main__':unittest.main(verbosity=2)
