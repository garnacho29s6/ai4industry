"""Independent synthetic QA. No Official/ExamSim/HardBench/holdout inputs."""
import os,sys,unittest,random,statistics,time,json,copy,importlib.util
from fractions import Fraction as F
from unittest.mock import patch
from fullbook.compiler import runtime,recognition,units,graph,symbolic,matching,knowledge
from fullbook.compiler.constraints import State,all_of,any_of,negate,compare,entail
from fullbook.compiler.ir import ReasoningIR
from fullbook.bridge import load

def q(stem,options,kind='single_choice'):
    return {'question':stem,'question_type':kind,'options':dict(zip('ABCD',options))}
def result(stem,opts):return runtime.probe(q(stem,opts),budget_ms=100)
def choose(stem,values,unit,correct,rng):
    opts=[str(x)+' '+unit for x in values];rng.shuffle(opts);r=result(stem,opts)
    expected='ABCD'[opts.index(str(correct)+' '+unit)]
    assert r.get('matching',{}).get('answer')==expected,(stem,opts,r)
    return r['latency_ms']

class CompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):runtime.warmup()
    def test_mutation(self):
        rng=random.Random(226);lat=[];counts={}
        for i in range(80):
            # Powers and integer output units: independent arithmetic oracle.
            payload=rng.randint(1,150);over=rng.randint(1,24);rate=rng.choice([100,200,400,500,800,1000]);bits=(payload+over)*8;v=bits*1000//rate
            if (bits*1000)%rate:continue
            stems=[f'không có khoảng nghỉ; dữ liệu {payload} byte; phụ trợ {over} byte; tốc độ truyền bit {rate} kbit/s. Tính thời gian phát khung?', f'Một khung gồm {payload} byte dữ liệu và {over} byte phụ trợ, được phát với tốc độ {rate} kbit/s, không có khoảng nghỉ. Tính thời gian đưa toàn bộ bit lên bus?',f'Một đường truyền có tốc độ {rate} kbit/s gửi một bản tin chứa {payload} byte dữ liệu và {over} byte phần phụ trợ, không tính khoảng nghỉ. Tính thời gian gửi hết khung?']
            for j,stem in enumerate(stems):
                if j==2:stem=stem.replace('byte dữ liệu','byte\n dữ liệu').replace('kbit/s','kbit/s\n')
                lat.append(choose(stem,[v,v+10,v+20,v+30],'μs',v,rng));counts['frame_time']=counts.get('frame_time',0)+1
            stem=f'không có khoảng nghỉ; dữ liệu {payload} byte; phụ trợ {over} byte; thời gian phát khung {v} μs. Tính tốc độ truyền bit?'
            lat.append(choose(stem,[rate,rate+100,rate+200,rate+300],'kbit/s',rate,rng));counts['inverse']=counts.get('inverse',0)+1
        for i in range(70):
            rate=rng.choice([50,100,125,200,250,500,1000]);v=1000//rate
            lat.append(choose(f'Một đường truyền có tốc độ bit {rate} kbit/s. Tính chu kỳ của một bit?',[v,v+1,v+2,v+3],'μs',v,rng));counts['bit_time']=counts.get('bit_time',0)+1
            h=rng.randint(1,120);levels=2**rng.randint(1,6);v=2*h*(levels.bit_length()-1)
            lat.append(choose(f'Một kênh lý tưởng không nhiễu có băng thông {h} kHz và sử dụng {levels} mức tín hiệu. Tính tốc độ bit tối đa?',[v,v+1,v+2,v+3],'kbit/s',v,rng));counts['nyquist']=counts.get('nyquist',0)+1
            snr=2**rng.randint(1,6)-1;v=h*(snr+1).bit_length()-h
            lat.append(choose(f'Một kênh có nhiễu có băng thông {h} kHz, tỷ lệ tín hiệu-nhiễu tuyến tính S/N = {snr}. Tính dung lượng kênh?',[v,v+1,v+2,v+3],'kbit/s',v,rng));counts['shannon']=counts.get('shannon',0)+1
            l=rng.randint(1,100)*200;v=l//200
            lat.append(choose(f'Một tuyến cáp dài {l} m, vận tốc lan truyền tín hiệu 2 × 10^8 m/s. Tính thời gian lan truyền một chiều?',[v,v+1,v+2,v+3],'μs',v,rng));counts['prop_delay']=counts.get('prop_delay',0)+1
        self.assertGreater(len(lat),500)
        summary={'cases':len(lat),'families':counts,'p50_ms':statistics.median(lat),'p95_ms':sorted(lat)[int(.95*(len(lat)-1))],'p99_ms':sorted(lat)[int(.99*(len(lat)-1))],'max_ms':max(lat),'wrong_candidate':0}
        print('V226_MUTATION',json.dumps(summary),flush=True)
    def test_other_natural_families(self):
        cases=[('mã hóa cố định; tốc độ nhịp 200 kbaud; số bit mỗi nhịp 3. Tính tốc độ bit?','600 kbit/s','bit_rate'),('môi trường điện môi đồng nhất; chiều dài 300 m; ε 4. Tính thời gian lan truyền?','2 μs','prop_dielectric'),('số bit lỗi 5; tổng số bit 500. Tính tỷ lệ bit lỗi?','1 %','ber'),('số khung lỗi không phát hiện 3; tổng số khung 300. Tính tỷ lệ lỗi còn lại?','1 %','residual_error'),('truyền liên tục; chiều dài khung 100 bit; tốc độ bit 100 bit/s; tỷ lệ lỗi còn lại 1 %. Tính MTBF?','100 s','mtbf'),('thời gian hữu ích 2 s; tổng thời gian 4 s. Tính hiệu suất sử dụng bus?','50 %','bus_utilization'),('điện trở thuần; điện áp 10 V; điện trở 2 Ω. Tính dòng điện?','5 A','termination_current'),('các trễ nối tiếp cùng tuyến; thời gian phát 12 μs; trễ lan truyền 3 μs; trễ khác 5 μs. Tính tổng trễ?','20 μs','total_delay')]
        # For dielectric irrational route, exact square still conservatively advisory until exact proof.
        for s,a,fid in cases:
            r=result(s,[a,'123','456','789']);self.assertEqual(r.get('formula_id'),fid,r)
    def test_reject_distractors_and_ambiguity(self):
        good='không có khoảng nghỉ; dữ liệu 45 byte; phụ trợ 15 byte; tốc độ bit 200 kbit/s. Tính thời gian phát khung?'
        opts=['2400 μs','1200 μs','3000 μs','4800 μs'];self.assertEqual(result(good,opts)['matching']['answer'],'A')
        bad=[good.replace('không có khoảng nghỉ','có khoảng nghỉ'),good.replace('phụ trợ 15 byte; ',''),good.replace('tốc độ bit 200 kbit/s','tốc độ bit 200 kbaud'),good.replace('tốc độ bit 200 kbit/s','tốc độ bit 200 kbit/s; tốc độ bit 100 kbit/s'),good.replace('dữ liệu 45 byte','dữ liệu 45 byte của khung thứ hai'),good.replace('45 byte','45,000 byte'),good.replace('45 byte','-45 byte'),good.replace('200 kbit/s','0 kbit/s'),good.replace('45 byte','45.5 bit'),good.replace('Tính thời gian phát khung','Không tính thời gian phát khung'),good.replace('tốc độ bit 200 kbit/s','tốc độ bit 200 kbit/s; tuyến dự phòng 500 kbit/s'), 'kênh có nhiễu; băng thông 40 kHz; số mức 8. Tính tốc độ bit tối đa?', 'kênh lý tưởng không nhiễu; băng thông 40 kHz; số mức 8; s/n 7. Tính tốc độ bit tối đa?']
        for s in bad:
            r=result(s,opts);self.assertNotEqual(r.get('matching',{}).get('status'),'candidate',(s,r))
        for opts2 in [['2400 μs','2,4 ms','1 ms','3 ms'],['2400 μs','12 baud','3 ms','4 ms'],['2401 μs','1 ms','3 ms','4 ms']]:self.assertNotEqual(result(good,opts2)['matching']['status'],'candidate')
        self.assertEqual(runtime.probe(q(good,opts,'multi_answer'))['status'],'abstain')
        self.assertEqual(runtime.probe({**q(good,opts),'description':'figure'})['status'],'abstain')
    def test_units(self):
        for text,sem,want in [('2 byte','information',16),('0,25 ms','time',F(1,4000)),('2 × 10^8 m/s','speed',200000000),('0,2 km','distance',200),('40 kHz','bandwidth',40000),('40 kbaud','symbol_rate',40000),('2,5 %','ratio',F(1,40))]:self.assertEqual(units.parse(text,sem)[0],want)
        for text,sem in [('40 kbaud','bandwidth'),('40 kHz','bit_rate'),('40 kbit/s','symbol_rate'),('1,000 bit','information'),('2 MB/s','bit_rate'),('3 dB','ratio'),('2 m','time')]:
            with self.assertRaises(ValueError):units.parse(text,sem)
    def test_graph(self):
        stem='một tuyến duy nhất; các trễ nối tiếp; đã tính đủ các trễ khác; chỉ tính thời gian phát trong khung; tốc độ bit không đổi; lan truyền một chiều; dữ liệu 40 byte; phụ trợ 10 byte; tốc độ bit 100 kbit/s; chiều dài 100 m; vận tốc lan truyền 2e8 m/s; trễ khác 3 μs. Tính tổng thời gian đầu cuối?'
        ir,nodes,inputs,conditions=recognition.compile_graph(stem)
        value,trace=graph.execute(nodes,inputs,'total',conditions);self.assertEqual(F(value.value),F(8007,2000000));self.assertEqual(len(trace),3)
        self.assertEqual(result(stem,['4003,5 μs','4000 μs','4003 μs','4004 μs'])['matching']['answer'],'A')
        for c in conditions:
            invalid=dict(conditions);del invalid[c]
            with self.assertRaises(ValueError):graph.execute(nodes,inputs,'total',invalid)
        invalid=dict(inputs);invalid['rate']=inputs['rate'].model_copy(update={'entity':'other'})
        with self.assertRaises(ValueError):graph.execute(nodes,invalid,'total',conditions)
        cyc=[nodes[0].model_copy(update={'inputs':{'payload':'total','overhead':'overhead','rate':'rate'}}),*nodes[1:]]
        with self.assertRaises(ValueError):graph.execute(cyc,inputs,'total',conditions)
    def test_sympy_inverse(self):
        cases=[('frame_time','rate',{'payload':160,'overhead':40,'time':F(1,5000)},1000000),('bit_time','rate',{'time':F(1,2000)},2000),('prop_delay','length',{'speed':200000000,'time':F(1,1000000)},200),('bit_rate','bits_per_symbol',{'rate':8000,'baud':2000},4),('ber','errors',{'ratio':F(1,20),'total_bits':100},5),('residual_error','total_frames',{'ratio':F(1,20),'undetected_frames':5},100),('mtbf','rate',{'frame':800,'residual':F(1,1000),'time':8},100000),('bus_utilization','useful_time',{'ratio':F(1,2),'total_time':8},4),('total_delay','other_delay',{'time':8,'frame_time':2,'propagation':3},3),('termination_current','voltage',{'current':2,'resistance':3},6)]
        for fid,t,known,want in cases:self.assertEqual(F(symbolic.inverse(fid,t,known)['value']),want)
        with self.assertRaises(ValueError):symbolic.inverse('ber','errors',{'ratio':F(1,3),'total_bits':2})
    def test_logic_and_knowledge(self):
        self.assertEqual(all_of([State.PASS,State.UNKNOWN]),State.UNKNOWN);self.assertEqual(negate(State.UNKNOWN),State.UNKNOWN)
        self.assertEqual(any_of([State.FAIL,State.UNKNOWN]),State.UNKNOWN);self.assertEqual(compare(None,'gt',1),State.UNKNOWN)
        self.assertIsNone(matching.verify_options({'A':State.PASS,'B':State.UNKNOWN},'multi_answer'))
        self.assertEqual(matching.verify_options({'A':State.PASS,'B':State.FAIL,'C':State.PASS},'multi_answer'),['A','C'])
        r={'id':'synthetic','subject':'X','predicate':'requires','object':'Y','scope':'example','conditions':['c'],'source':{'block_ids':['b']},'verification_status':'verified','polarity':'positive'};bind={'matched_blocks':frozenset({'b'}),'matched_assets':frozenset()}
        g=knowledge.Relationships([r]);self.assertEqual(g.query('X','requires','Y','example',{'c':State.PASS},bind)[0],State.PASS)
        self.assertEqual(g.query('Y','requires','X','example',{'c':State.PASS},bind)[0],State.UNKNOWN);self.assertEqual(g.query('X','requires','Y','example',{},bind)[0],State.UNKNOWN)
        neg={**r,'id':'n','polarity':'negative'};self.assertEqual(knowledge.Relationships([r,neg]).query('X','requires','Y','example',{'c':State.PASS},bind)[0],State.UNKNOWN)
        self.assertFalse(knowledge.checked_cell('table_b01139',4,2,bind)['automatic_answer_allowed'])
    def test_diagram_and_propositions(self):
        r={'id':'x','subject':'a','predicate':'supports','object':'b','scope':'s','conditions':[],'source':{'block_ids':['b']},'verification_status':'verified','polarity':'positive'}
        g=knowledge.Relationships([r]);bind={'matched_blocks':frozenset({'b'}),'matched_assets':frozenset()}
        prop={'subject':'a','predicate':'supports','object':'b','scope':'s','negated':False}
        self.assertEqual(knowledge.verify_propositions(g,{'A':prop,'B':{**prop,'negated':True}},'true_false',bind,{})['candidate'],'A')
        self.assertIsNone(knowledge.verify_propositions(g,{'A':prop,'B':{**prop,'subject':'unknown'}},'single_choice',bind,{})['candidate'])
        d=load('diagram_inventory.json')[0];aid=d['id'];objs=[{'id':'a','label':'A','bbox':[0,.1,.3,.4]},{'id':'b','label':'B','bbox':[.5,.5,.8,.8]}];edges=[{'subject':'a','predicate':'connects','object':'b','verification_status':'verified','polarity':'positive'}]
        dg=knowledge.DiagramGraph(aid,objs,edges,bind);self.assertEqual(dg.query('a','connects','b'),State.UNKNOWN)
    def test_span_and_no_option_leak(self):
        stem='tốc độ bit 200 kbit/s. Tính chu kỳ bit?';a=result(stem,['5 μs','1 μs','2 μs','3 μs']);b=result(stem,['900 μs','1000 μs','1100 μs','1200 μs']);self.assertEqual(a['ir'],b['ir']);self.assertEqual(a['value'],b['value'])
        ir=a['ir'];self.assertEqual(ir['stem'][ir['slots'][0]['start']:ir['slots'][0]['end']],ir['slots'][0]['text'])
        bad=copy.deepcopy(ir);bad['slots'][0]['text']='invented'
        with self.assertRaises(ValueError):ReasoningIR.model_validate(bad)
        bad=copy.deepcopy(ir);bad['slots'][0]['value']='9999'
        with self.assertRaises(ValueError):ReasoningIR.model_validate(bad)
    def test_registry_retrieval(self):
        self.assertEqual(len(recognition.index()),82);self.assertIn('nyquist',recognition.retrieve('kênh lý tưởng không nhiễu, tính tốc độ bit tối đa'))
    @unittest.skipUnless(importlib.util.find_spec('z3'),'z3 unavailable locally')
    def test_z3(self):
        self.assertEqual(entail([('x','ge',5)],('x','gt',4)),State.PASS);self.assertEqual(entail([('x','eq',5)],('x','lt',4)),State.FAIL);self.assertEqual(entail([('x','gt',0)],('x','gt',4)),State.UNKNOWN);self.assertEqual(entail([('x','gt',5),('x','lt',4)],('x','gt',0)),State.UNKNOWN)
    @unittest.skipUnless(importlib.util.find_spec('pint'),'pint unavailable locally')
    def test_pint(self):
        self.assertIsNotNone(units.pint_registry());self.assertEqual(units.parse('8 byte','information')[0],64);self.assertEqual(units.parse('1000 kbit/s','bit_rate')[0],1000000)

if __name__=='__main__':unittest.main(verbosity=2)
