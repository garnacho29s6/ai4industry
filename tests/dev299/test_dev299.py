import copy,json,unittest
from collections import Counter
from pathlib import Path
from verified299 import CompletedKnowledge,make_claim,blocks,records
from verified297 import VerifiedKnowledge
from audit296 import audit
from audit297 import review_inventory
from global296 import catalogue,fingerprint
from fullbook.compiler.text_reasoning import issue_pages

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.v=CompletedKnowledge();cls.e={x['id']:x for x in cls.v.entries};cls.b={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
 def c(self,i,**kwargs):return make_claim(self.e[i],**kwargs)
 def ev(self,c,b=None,**kw):return self.v.evaluate(c,self.b if b is None else b,**kw)['state']
 def test_coverage_and_sweep(self):
    items,_,old=review_inventory();pending={i['id'] for i in items if i['kind']=='facts' and i['status']=='pending_review'};new={e['id'] for e in self.v.entries if e['kind']=='facts'};self.assertEqual(new,pending);self.assertEqual(len(new),55);self.assertEqual(len(self.e),71);self.assertEqual(old['combined_structured_facts']+len(new),213)
    for e in self.v.entries:
      c=make_claim(e);r=self.v.evaluate(c,self.b);self.assertEqual(r['state'],'PASS',(e['id'],r));self.assertFalse(r['automatic_answer_allowed']);self.assertEqual(r['evidence'][0]['id'],e['id'])
 def test_quarantine_is_local(self):
    from fullbook.compiler.universal_knowledge import knowledge,eligible
    kb=knowledge();n=0
    for e in self.v.entries:
      if set(e['source']['pdf_pages'])&issue_pages():
        self.assertFalse(eligible(kb.rows[(e['kind'],e['id'])],self.b));self.assertEqual(self.ev(make_claim(e)),'PASS');n+=1
    print('DEV299_LOCAL_REVIEW',n)
 def test_modes_and_units(self):
    for i,v,u in [('b00709_r3_c1','0.05','mm'),('b00709_r5_c3','100','GHz'),('b01441_r4_c2','2','km'),('constraint_fact_modbus_crc_width','2','byte'),('rs485_term','0.12','kΩ'),('constraint_fact_mbp_rate','31250','bit/s')]:self.assertEqual(self.ev(self.c(i,value=v,unit=u)),'PASS')
    for i in ('rs485_term','b01441_r4_c2','constraint_fact_mbp_rate'):self.assertEqual(self.ev(self.c(i)|{'mode':'exact'}),'UNKNOWN')
    self.assertEqual(self.ev(self.c('b00709_r5_c2')|{'attribute':'bandwidth'}),'UNKNOWN')
    self.assertEqual(self.ev(self.c('b00709_r3_c1')|{'id':'b00709_r3_c2'}),'UNKNOWN')
 def test_bound_not_membership(self):
    for i in ('constraint_fact_ff_payload','constraint_fact_mbp_station_count','constraint_fact_mbp_repeaters','ethernet_min','constraint_fact_mbp_sources'):
      self.assertEqual(self.ev(self.c(i,op='member')),'UNKNOWN');self.assertEqual(self.ev(self.c(i,op='eq')),'UNKNOWN')
    self.assertEqual(self.ev(self.c('constraint_fact_ff_payload',op='gt',value='251')),'FAIL');self.assertEqual(self.ev(self.c('ethernet_min',op='lt',value='64')),'FAIL')
 def test_domain(self):
    for i,lo,hi in [('constraint_fact_devicenet_mac',0,63),('constraint_fact_modbus_address',0,247),('constraint_fact_can_payload',0,8),('constraint_fact_ethernet_data_pad',46,1500),('constraint_fact_ethernet_beb',0,1023)]:
      for v,s in [(lo,'PASS'),(hi,'PASS'),(hi+1,'FAIL')]:self.assertEqual(self.ev(self.c(i,value=str(v))),s)
      self.assertEqual(self.ev(self.c(i,op='eq',value=str(hi))),'UNKNOWN')
      self.assertEqual(self.ev(self.c(i,value='1.5')),'UNKNOWN')
      self.assertEqual(self.ev(self.c(i,op='le',value=str(hi))),'PASS')
    self.assertEqual(self.ev(self.c('constraint_fact_modbus_address',value='0')|{'scope':'unicast'}),'UNKNOWN');self.assertEqual(self.ev(self.c('constraint_fact_can_payload',value='7',unit='bit')),'UNKNOWN')
 def test_directed_logic(self):
    a=self.c('edge_rule_036');b=self.c('edge_rule_037');atom=lambda c:{'op':'atom','claim':c};N=lambda c:{'op':'not','child':atom(c)}
    self.assertEqual(self.ev(a),'PASS');self.assertEqual(self.ev(a|{'op':'ne'}),'FAIL');self.assertEqual(self.ev(a|{'attribute':'includes'}),'UNKNOWN');self.assertEqual(self.ev(a|{'value':'anything'}),'UNKNOWN')
    for op,children,expected in [('and',[atom(a),atom(b)],'PASS'),('and',[atom(a),N(b)],'FAIL'),('or',[N(a),atom(b)],'PASS'),('or',[N(a),N(b)],'FAIL')]:self.assertEqual(self.v.logic({'op':op,'children':children},self.b)['state'],expected)
    self.assertEqual(self.v.logic({'op':'or','children':[atom(a),atom(b|{'scope':'unbound'})]},self.b)['state'],'UNKNOWN')
    self.assertEqual(self.v.logic({'op':'implies','children':[atom(a),atom(b)]},self.b)['state'],'UNKNOWN')
    x=atom(a)
    for _ in range(6):x={'op':'not','child':x}
    self.assertEqual(self.v.logic(x,self.b)['state'],'UNKNOWN')
 def test_unknown_logic(self):
    a={'op':'atom','claim':self.c('constraint_fact_ff_payload',op='eq')};b={'op':'atom','claim':self.c('edge_rule_036')}
    self.assertEqual(self.v.logic({'op':'and','children':[a,b]},self.b)['state'],'UNKNOWN');self.assertEqual(self.v.logic({'op':'not','child':a},self.b)['state'],'UNKNOWN');self.assertEqual(self.v.logic({'op':'or','children':[a,b]},self.b)['state'],'PASS')
 def test_mutations(self):
    n=0
    for e in self.v.entries:
      c=make_claim(e);bad=[c|{k:'changed'} for k in ('entity','attribute','scope','mode','dimension','kind','id','op')]+[c|{'conditions':e['conditions']+['extra']},c|{'unit':'invalid'}]
      if e['conditions']:bad+=[c|{'conditions':e['conditions'][1:]}]
      for x in bad:self.assertEqual(self.ev(x),'UNKNOWN',(e['id'],x));n+=1
      for b in e['source']['block_ids']:
        self.assertEqual(self.ev(c,{'matched_blocks':self.b['matched_blocks']-{b}}),'UNKNOWN');self.assertEqual(self.ev(c,self.b|{'mismatched_blocks':{b}}),'UNKNOWN');n+=2
      self.assertEqual(self.ev(c,pool=set()),'UNKNOWN');self.assertEqual(self.ev(c,pool={e['kind']+':'+e['id']}),'PASS');self.assertEqual(self.ev(c,budget_ms=0),'UNKNOWN');n+=2
    print('DEV299_REJECTIONS',n)
 def test_options(self):
    n=0;rev={'eq':'ne','ge':'lt','le':'gt','member':'not_member'}
    for e in self.v.entries:
      a=make_claim(e);b=a|{'op':rev[a['op']]}
      for opts,ans,neg in [({'A':a,'B':b},'A',False),({'A':b,'B':a},'B',False),({'A':a,'B':b},'B',True),({'A':b,'B':a},'A',True)]:self.assertEqual(self.v.options(opts,self.b,negative=neg)['candidate'],ans);n+=1
      self.assertIsNone(self.v.options({'A':a,'B':b|{'scope':'wrong'}},self.b)['candidate'])
    self.assertIsNone(self.v.options({'A':self.c('constraint_fact_modbus_crc_width'),'B':self.c('constraint_fact_modbus_crc_width',value='2',unit='byte')},self.b,kind='multi_answer')['candidate']);print('DEV299_OPTION_MUTATIONS',n)
 def test_record_tamper(self):
    e=self.e['b01441_r1_c2'];r=records('facts')[e['id']];old=r['value'];r['value']='999 m'
    try:self.assertEqual(self.ev(make_claim(e)),'UNKNOWN')
    finally:r['value']=old
 def test_catalogue_unchanged(self):
    a,*_=audit();c=catalogue(a);self.assertEqual(len(c),4044);ids={x['id'] for x in c};self.assertTrue({e['kind']+':'+e['id'] for e in self.v.entries}<=ids)
    self.assertEqual(fingerprint(c),__import__('replay298').CATALOGUE_SHA)
if __name__=='__main__':unittest.main(verbosity=2)
