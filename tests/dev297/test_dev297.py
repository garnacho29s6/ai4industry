import copy, unittest, json
from collections import Counter
from fractions import Fraction
from verified297 import VerifiedKnowledge,UNITS,bound_state,number
from fullbook.bridge import blocks
from fullbook.compiler.constraints import State
from audit296 import audit

def claim(e,op=None,value=None,unit=None):
    d=e['dimension'];v=e['value'] if value is None else value
    if value is None and d.startswith('bipolar_'):v='±'+v
    return {k:copy.deepcopy(e[k]) for k in ('entity','attribute','scope','context','dimension','mode')} | {'op':op or e['relation'],'value':v,'unit':unit if unit is not None else (None if d=='literal' else next(iter(UNITS[d])))}
def altered(c,**kw):return copy.deepcopy(c)|kw
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.v=VerifiedKnowledge();cls.b={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
 def eval(self,c,b=None,budget=80):return self.v.evaluate(c,self.b if b is None else b,budget)['state']
 def get(self,i,attr=None):return next(e for e in self.v.entries if e['id']==i and (attr is None or attr==e['attribute']))
 def test_review_sweep(self):
    self.assertEqual(len(self.v.entries),124)
    for e in self.v.entries:
        c=claim(e);r=self.v.evaluate(c,self.b);self.assertEqual(r['state'],'PASS',(e['id'],r));self.assertFalse(r['automatic_answer_allowed']);self.assertEqual(r['evidence'][0]['record_id'],e['id'])
 def test_no_overlap(self):
    rows,*_=audit();old={r['id'] for r in rows if r['offline_group_ready']};new={e['id'] for e in self.v.entries if e['kind']=='facts'};self.assertEqual((len(old),len(new),len(old&new)),(47,111,0))
 def test_bound_not_endpoint(self):
    for e in self.v.entries:
        if e['mode']!='bound':continue
        c=claim(e);r=self.eval(altered(c,op='eq'));self.assertEqual(r,'FAIL' if e['relation']=='lt' else 'UNKNOWN',e['id'])
        # Logical complement of the proven bound is false.
        self.assertEqual(self.eval(altered(c,op={'le':'gt','lt':'ge','ge':'lt'}[e['relation']])),'FAIL')
 def test_bipolar(self):
    for e in self.v.entries:
        if not e['dimension'].startswith('bipolar_'):continue
        c=claim(e);self.assertEqual(self.eval(altered(c,value=e['value'])),'UNKNOWN');self.assertEqual(self.eval(altered(c,op='le')),'UNKNOWN')
    e=self.get('b00577_r7_c3');self.assertEqual(self.eval(claim(e,value='±200',unit='mV')),'PASS');self.assertEqual(self.eval(claim(e,value='200',unit='mV')),'UNKNOWN')
 def test_conversion(self):
    tests=[('b00674_r1_c1','0.00000008','m²','wire cross section'),('b00674_r2_c1','320','μm','wire diameter'),('b00674_r3_c1','436','Ω/km','wire resistance per length'),('b00559_r5_c3','2.5','nF',None),('b00559_r8_c2','-3000','mV',None),('b01371_r3_c3','0.4','km',None),('b00586_r4_c3','30','percent_bit_time',None),('interbus_total','13','km',None)]
    for i,v,u,a in tests:self.assertEqual(self.eval(claim(self.get(i,a),value=v,unit=u)),'PASS',(i,u))
 def test_context_and_source_mutations(self):
    n=0
    for e in self.v.entries:
        c=claim(e)
        for bad in [altered(c,scope=e['scope']+' changed'),altered(c,entity='other'),altered(c,attribute=e['attribute']+' khác'),altered(c,context=e['context']|{'extra':'unknown'}),altered(c,dimension='unknown'),altered(c,mode='automatic')]:
            self.assertEqual(self.eval(bad),'UNKNOWN',(e['id'],bad));n+=1
        for bid in e['source']['block_ids']:
            self.assertEqual(self.eval(c,{'matched_blocks':self.b['matched_blocks']-{bid}}),'UNKNOWN');self.assertEqual(self.eval(c,self.b|{'mismatched_blocks':{bid}}),'UNKNOWN');n+=2
        if e['context']:
            for k in e['context']:
                ctx=copy.deepcopy(e['context']);ctx.pop(k);self.assertEqual(self.eval(altered(c,context=ctx)),'UNKNOWN');n+=1
        self.assertEqual(self.eval(c,budget=0),'UNKNOWN');n+=1
    print('DEV297_REJECTIONS',n)
 def test_grouped_rates(self):
    e=self.get('b00876_r1_c1');c=claim(e);self.assertEqual(self.eval(altered(c,context={'cable':'STP A','rate_kbit_s':'93,75'})),'PASS');self.assertEqual(self.eval(altered(c,context={'cable':'STP A','rate_kbit_s':'94'})),'UNKNOWN');self.assertEqual(self.eval(altered(c,context={'cable':'STP B','rate_kbit_s':'93.75'})),'UNKNOWN')
 def test_edges_open_world(self):
    for e in self.v.entries:
        if e['mode']=='edge':
            c=claim(e);self.assertEqual(self.eval(altered(c,op='ne')),'FAIL');self.assertEqual(self.eval(altered(c,value='unknown relation object')),'UNKNOWN');self.assertEqual(self.eval(altered(c,op='ne',value='unknown relation object')),'UNKNOWN')
 def test_mutated_record(self):
    e=self.get('devnet_branch');r=self.v.kb.rows[('facts',e['id'])].raw;old=r['value'];r['value']=8
    try:self.assertEqual(self.eval(claim(e)),'UNKNOWN')
    finally:r['value']=old
 def test_options(self):
    n=0
    for e in self.v.entries:
        a=claim(e);b=altered(a,op={'eq':'ne','lt':'ge','le':'gt','ge':'lt'}[a['op']]);
        for opts,expected,negative in [({'A':a,'B':b},'A',False),({'B':a,'A':b},'B',False),({'A':a,'B':b},'B',True),({'B':a,'A':b},'A',True)]:
            result=self.v.options(opts,self.b,negative=negative);self.assertEqual(result['candidate'],expected,(e['id'],result));n+=1
        self.assertIsNone(self.v.options({'A':a,'B':altered(b,scope='unknown')},self.b)['candidate']);self.assertIsNone(self.v.options({'A':a,'B':copy.deepcopy(a)},self.b)['candidate'])
    print('DEV297_OPTION_MUTATIONS',n)
 def test_wrong_units(self):
    for e in self.v.entries:
        if e['dimension']!='literal':self.assertEqual(self.eval(altered(claim(e),unit='Hz')),'UNKNOWN')
    e=self.get('devnet_stations');self.assertEqual(self.eval(claim(e,value='64.5')),'UNKNOWN');self.assertEqual(self.eval(claim(e,value='-1')),'UNKNOWN')
 def test_local_table_quarantine(self):
    from fullbook.compiler.universal_knowledge import eligible
    from fullbook.compiler.text_reasoning import issue_pages
    local=[e for e in self.v.entries if e.get('local_table_review')];self.assertEqual(len(local),54);self.assertTrue({114,115}<=issue_pages())
    for e in local:
        self.assertFalse(eligible(self.v.kb.rows[('facts',e['id'])],self.b));self.assertEqual(self.eval(claim(e)),'PASS');self.assertEqual(self.eval(altered(claim(e),mode='bound')),'UNKNOWN')
    e=self.get('b00640_r3_c4');c=claim(e);self.assertEqual(self.eval(c),'PASS');self.assertEqual(self.eval(altered(c,context={'supply_type':'IV','total_current_ma':'250','area_mm2':'0.8'})),'FAIL');self.assertEqual(self.eval(altered(c,context={'supply_type':'IV','total_current_ma':'500','area_mm2':'0.8'})),'FAIL')
    self.assertEqual(self.eval(altered(c,context={'supply_type':'IV','area_mm2':'0.8'})),'UNKNOWN');self.assertEqual(self.eval(altered(c,context={'supply_type':'IV','total_current_ma':'200','area_mm2':'0.8'})),'UNKNOWN')
    p=self.get('b00637_r1_c4');self.assertEqual(self.eval(claim(p,value='1.8',unit='W')),'PASS');self.assertEqual(self.eval(claim(p,value='1.485',unit='W')),'FAIL')
 def test_safety_policy(self):
    for e in self.v.entries:self.assertFalse(e['automatic_answer_allowed'])
    for i in ['rs485_term','constraint_fact_modbus_address','constraint_fact_devicenet_mac','asi_call','ethernet_min']:
        self.assertNotIn(i,{e['id'] for e in self.v.entries})
if __name__=='__main__':unittest.main(verbosity=2)
