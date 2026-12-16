import io,json,tempfile,struct,subprocess,sys,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
import parameter_audit as pa
from competition_v215 import session,resource_ids,display
from quick_v215 import probe,CASES

MOCK=r'''
import sys,time
from ai4industry import engine
from ai4industry.policy import output_cap
from ai4industry.prompt import prompt_for
import v215_overlay as o
import v29_overlay as k
from test_v214 import q
calls=[];responses=[]
def inputs(self,q,evidence,cond):return prompt_for(q,'context',cond)
def gen(self,q,evidence,cond,deadline):
 cap=output_cap(cond,q);calls.append((cond,cap,self._model_inputs(q,evidence,cond)))
 raw,hit=responses.pop(0)
 return dict(raw=raw,condition=cond,input_tokens=100,output_tokens=5,visual_tokens=0,preprocess_seconds=.01,generation_seconds=.1,hit_max_new_tokens=hit)
engine.AI4Industry._generate=gen;engine.AI4Industry._model_inputs=inputs
mode=sys.argv[1];o.install(mode)
a=object.__new__(engine.AI4Industry)
class M:
 def generate(self,*args,**kw):pass
a.model=M()
def invoke(stem,kind,options,raw,cond='R1',evidence=None):
 calls.clear();responses[:]=[(raw,False)];r=a._generate(q(stem,options,kind),evidence or {},cond,time.perf_counter()+60);assert not responses and len(calls)==1,(calls,r);return r
# In all modes the verified KB works and old solver remains intact.
x=k.candidate(q('Mã FT2 có 9 byte dữ liệu. Tổng số bit của bức điện là bao nhiêu?',['72 bit','80 bit','88 bit','96 bit']),formula=True,facts=True,rules=True)
assert x['status']=='solved' and x['answer']=='B',x
x=k.candidate(q('Mô hình ISO/OSI có mấy lớp?',['5','7','3','9']),formula=True,facts=True,rules=True);assert x['answer']=='B',x
if mode=='v215_accuracy':
 r=invoke('Giả sử có 3 trạm, nhận định sau đúng hay sai?','true_false',['Đúng','Sai'],'Đúng.\nFINAL: True');assert '20 từ' in calls[0][2]
elif mode=='v215_race':
 r=invoke('Tại sao dùng TCP?','single_choice',['a','b','c','d'],'FINAL: B');assert calls[0][0]=='R3' and r['v213']['direct']
else:
 r=invoke('Tại sao dùng TCP?','single_choice',['a','b','c','d'],'Lý do.\nFINAL: B');assert '6 từ' in calls[0][2] and r['v213']['short']
 r=invoke('Giả sử có 3 trạm, nhận định sau đúng hay sai?','true_false',['Đúng','Sai'],'Đúng.\nFINAL: True')
 assert ('6 từ' if mode=='v215_speed' else '20 từ') in calls[0][2]
# No cap cut and no second call for visual, except the isolated tail prompt ablation.
r=invoke('Tại sao dùng TCP?','single_choice',['a','b','c','d'],'Lý do.\nFINAL: B',evidence={'images':[1]})
assert calls[0][0]=='R1' and calls[0][1]==256
assert ('6 từ' if mode=='v215_tail' else '20 từ') in calls[0][2]
r=invoke('Tính độ dài cáp?','single_choice',['a','b','c','d'],'Lý do.\nFINAL: B',cond='CALC');assert calls[0][:2]==('CALC',384)
r=invoke('Giả sử có 3 trạm, nhận định sau đúng hay sai?','true_false',['Đúng','Sai'],'Đúng.\nFINAL: False');assert r['v215']['explicit_conflict'] and not r['v215']['auto_flip'] and 'False' in r['raw']
try:o.install(mode)
except RuntimeError:pass
else:raise AssertionError('double installation accepted')
'''

def write_tensor(path,desc):
    offset=0;head={}
    for name,shape in desc.items():
        import math
        end=offset+2*math.prod(shape);head[name]={'dtype':'F16','shape':shape,'data_offsets':[offset,end]};offset=end
    h=json.dumps(head).encode();path.write_bytes(struct.pack('<Q',len(h))+h+b'\0'*offset)

class Tests(unittest.TestCase):
    def runmode(self,m):subprocess.run([sys.executable,'-c',MOCK,m],check=True)
    def test_accuracy(self):self.runmode('v215_accuracy')
    def test_balanced(self):self.runmode('v215_balanced')
    def test_speed(self):self.runmode('v215_speed')
    def test_race(self):self.runmode('v215_race')
    def test_profile(self):self.runmode('v215_profile')
    def test_tail(self):self.runmode('v215_tail')
    def test_checkpoint_count(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'config.json').write_text('{}');write_tensor(p/'model.safetensors',{'vision.weight':[2,3],'text.weight':[4,5]})
            self.assertEqual(pa.checkpoint(p)['stored_elements'],26)
    def test_shards(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'config.json').write_text('{}');write_tensor(p/'x.safetensors',{'a':[2]});write_tensor(p/'y.safetensors',{'b':[3]});(p/'model.safetensors.index.json').write_text(json.dumps({'weight_map':{'a':'x.safetensors','b':'y.safetensors'}}));self.assertEqual(pa.checkpoint(p)['stored_elements'],5)
            (p/'y.safetensors').unlink()
            with self.assertRaises(ValueError):pa.checkpoint(p)
    def test_packed_reject(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'config.json').write_text('{"quantization_config":{"bits":4}}');write_tensor(p/'model.safetensors',{'a':[1]})
            with self.assertRaises(ValueError):pa.checkpoint(p)
    def test_bad_header(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.safetensors';p.write_bytes(b'123')
            with self.assertRaises(ValueError):pa.header(p)
    def test_total_and_tii(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);m=p/'models';a=p/'adapter';a.mkdir();m.mkdir()
            for d in ('generator','encoder','budget_tokenizer'):(m/d).mkdir()
            for d in ('generator','encoder'):
                (m/d/'config.json').write_text('{}');write_tensor(m/d/'model.safetensors',{'a':[2,3]})
            (a/'adapter_config.json').write_text('{}');write_tensor(a/'adapter_model.safetensors',{'lora':[2]});w=p/'tii.json';w.write_text('{"weights":[1,2,3]}');h=hashlib.sha256(w.read_bytes()).hexdigest();(p/'release_manifest.json').write_text(json.dumps({'tii.json':h}))
            with patch.object(pa,'TII_SHA',h):r=pa.audit(m,a,p)
            self.assertTrue(r['checkpoint_budget_pass']);self.assertEqual(r['total_stored_tensor_elements'],14);self.assertEqual(r['tii']['numeric_elements'],3);self.assertGreater(r['budgeted_elements'],14)
            self.assertFalse(pa.audit(m,a)['checkpoint_budget_pass'])
            write_tensor(m/'budget_tokenizer'/'unexpected.safetensors',{'a':[1]})
            with self.assertRaises(ValueError):pa.audit(m,a,p)
    def test_missing_tii(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'release_manifest.json').write_text('{}')
            with self.assertRaises(ValueError):pa.tii_budget(p)
    def test_persistent_session(self):
        class AI:
            def __init__(self):
                for n in ('model','encoder','indexes','emb','builder','processor'):setattr(self,n,object())
                self.calls=[]
            def predict_raw_with_trace(self,raw,**kw):self.calls.append((raw,kw));return dict(valid=True,answer='B',canonical_answer='B',method='primary',route='R1')
        a=AI();i=resource_ids(a);feed=iter(['sc Test? a, x b, y','/status','ma Test? a, x b, y','/exit']);out=[];log=io.StringIO()
        n=session(a,read=lambda _:next(feed),write=lambda s,**kw:out.append(s),log=log,guard_kwargs={'tii_mode':'guard'})
        self.assertEqual(n,2);self.assertEqual(i,resource_ids(a));self.assertEqual(len(a.calls),2);self.assertEqual(a.calls[0][1]['tii_mode'],'guard');self.assertEqual(len(log.getvalue().splitlines()),2);self.assertIn('ĐÁP ÁN: B',out)
    def test_invalid_display(self):self.assertIn('INVALID',display({'valid':False,'answer':'B'}))
    def test_quick_probe_checks_exact_options(self):
        def fake(raw):
            item=next(x for x in CASES if x[0]==raw);return {'question_type':item[1],'options':{**item[2],'A':'wrong'},'question':raw},'test'
        self.assertTrue(all(not x['passed'] for x in probe(fake)))
if __name__=='__main__':unittest.main(verbosity=2)
