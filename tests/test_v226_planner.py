import unittest,os,json,types,io,contextlib
from unittest.mock import patch
from fullbook.compiler.planner import decode,validate,make_prompt,shortlist,experiment,generate_with_resident
from fullbook.compiler.runtime import warmup
from service import Service

def fixture(p=43,o=17,r=400):
 stem=f'Khung đang xét gồm {p} byte dữ liệu và {o} byte phụ trợ, trên bus tốc độ bit {r} kbit/s, không có khoảng nghỉ. Hãy cho biết thời gian phát khung?'
 ans=(p+o)*8000//r
 opts={k:f'{n} μs' for k,n in zip('ABCD',(ans+2,ans,ans+3,ans+1))}
 plan={'formula_id':'frame_time','target_quote':'Hãy cho biết thời gian phát khung?','slots':[{'role':'payload','quote':f'{p} byte dữ liệu','quantity':f'{p} byte'},{'role':'overhead','quote':f'{o} byte phụ trợ','quantity':f'{o} byte'},{'role':'rate','quote':f'tốc độ bit {r} kbit/s','quantity':f'{r} kbit/s'}]}
 raw='Câu 1. (Chọn 1 đáp án)\n'+stem+'\n'+'\n'.join(f'{k}. {v}' for k,v in opts.items())
 return stem,opts,plan,raw
class Planner(unittest.TestCase):
 @classmethod
 def setUpClass(cls):warmup()
 def test_mutations(self):
  for i in range(1,101):
   with self.subTest(i=i):
    stem,opts,p,_=fixture(i+20,i+7,400)
    out=validate(stem,decode(json.dumps(p)),shortlist(stem),opts)
    self.assertEqual(out.get('matching',{}).get('answer'),'B',out);self.assertFalse(out['automatic_answer_allowed']);self.assertFalse(out['semantic_scope_verified'])
 def test_reject(self):
  stem,opts,p,_=fixture()
  import copy
  cases=[]
  q=copy.deepcopy(p);q['slots'][0]['quantity']='44 byte';cases.append((stem,q))
  q=copy.deepcopy(p);q['slots'][0]['role']='overhead';cases.append((stem,q))
  q=copy.deepcopy(p);q['slots'][0]['role'],q['slots'][1]['role']=q['slots'][1]['role'],q['slots'][0]['role'];cases.append((stem,q))
  q=copy.deepcopy(p);q['formula_id']='nyquist';cases.append((stem,q))
  q=copy.deepcopy(p);q['slots'][0]['quote']='dữ liệu';cases.append((stem,q))
  q=copy.deepcopy(p);q['target_quote']='Khung đang xét';cases.append((stem,q))
  cases.extend((s,p) for s in (stem.replace('không có khoảng nghỉ','có khoảng nghỉ'),stem.replace('Khung đang xét','Khung đang xét và khung khác'),stem.replace('trên bus','trên bus số 5'),stem.replace('không có khoảng nghỉ','không tính phụ trợ, không có khoảng nghỉ')))
  for s,q in cases:
   with self.subTest(s=s,q=q):self.assertEqual(validate(s,decode(json.dumps(q)),shortlist(s),opts)['status'],'abstain')
  for bad in ('{}','{"formula_id":"a","formula_id":"b"}','```json\n{}\n```','[]'):
   with self.assertRaises(ValueError):decode(bad)
 def test_ambiguous_options(self):
  stem,opts,p,_=fixture();opts['A']=opts['B'];r=validate(stem,decode(json.dumps(p)),shortlist(stem),opts);self.assertEqual(r['matching']['status'],'unknown')
 def test_graph(self):
  stem='Một khung gồm 43 byte dữ liệu và 17 byte phụ trợ, tốc độ bit 400 kbit/s, chiều dài tuyến 200 m, vận tốc lan truyền 2×10^8 m/s, tổng trễ khác 3 μs; các trễ nối tiếp cùng tuyến, lan truyền một chiều. Hãy tính tổng thời gian đầu cuối?'
  vals={'payload':('43 byte dữ liệu','43 byte'),'overhead':('17 byte phụ trợ','17 byte'),'rate':('tốc độ bit 400 kbit/s','400 kbit/s'),'length':('chiều dài tuyến 200 m','200 m'),'speed':('vận tốc lan truyền 2×10^8 m/s','2×10^8 m/s'),'other_delay':('tổng trễ khác 3 μs','3 μs')}
  p=decode(json.dumps({'formula_id':'frame_plus_propagation','target_quote':'Hãy tính tổng thời gian đầu cuối?','slots':[{'role':k,'quote':q,'quantity':v} for k,(q,v) in vals.items()]}))
  r=validate(stem,p,shortlist(stem),dict(A='1200 μs',B='1204 μs',C='1203 μs',D='1205 μs'));self.assertEqual(r.get('matching',{}).get('answer'),'B',r)
 def test_experiment_modes(self):
  stem,opts,p,raw=fixture();baseline={'valid':True,'method':'primary','answer':'C','raw':json.dumps(p)};calls=[]
  def gen(prompt):calls.append(prompt);return json.dumps(p)
  with contextlib.nullcontext():
   for mode,count in [('off',0),('trace',0),('diagnostic',1)]:
    with patch.dict(os.environ,{'AI4I_V226_PLANNER':mode}):
     r=experiment(raw,baseline,{'status':'abstain'},generate=gen);self.assertEqual(len(calls),count)
     if mode!='off':self.assertEqual(r['matching']['answer'],'B');self.assertEqual(r['extra_inference'],count)
   self.assertNotIn('1202 μs',calls[0]);self.assertNotIn('A. ',calls[0])
   with patch.dict(os.environ,{'AI4I_V226_PLANNER':'diagnostic'}):
    self.assertIsNone(experiment(raw,baseline,{'matching':{'status':'candidate'}},generate=gen));self.assertEqual(len(calls),1)
    self.assertIsNone(experiment(raw,{**baseline,'visual_tokens':1},{'status':'abstain'},generate=gen));self.assertEqual(len(calls),1)
 def test_resident_adapter_mock(self):
  import torch
  class Tokenizer:
   chat_template='fixture'
   def apply_chat_template(self,messages,**kw):
    self.messages=messages;return 'mock prompt'
   def __call__(self,text,**kw):return {'input_ids':torch.tensor([[1,2,3]]),'attention_mask':torch.tensor([[1,1,1]])}
   def decode(self,ids,**kw):self.output=ids.tolist();return '{}'
  class Model:
   def __init__(self):self.calls=0
   def get_input_embeddings(self):return types.SimpleNamespace(weight=torch.zeros(1))
   def generate(self,**kw):
    self.calls+=1;self.kw=kw;return torch.tensor([[1,2,3,4,5]])
  tok=Tokenizer();model=Model();ai=types.SimpleNamespace(processor=types.SimpleNamespace(tokenizer=tok),model=model)
  self.assertEqual(generate_with_resident(ai,'test'),'{}');self.assertEqual(model.calls,1);self.assertEqual(tok.output,[4,5]);self.assertEqual(model.kw['max_new_tokens'],384);self.assertFalse(model.kw['do_sample'])
 def test_service_no_override(self):
  _,_,_,raw=fixture();ai=types.SimpleNamespace(**{k:object() for k in ('model','encoder','builder','indexes','emb','processor')});r={'valid':True,'answer':'C','method':'primary'}
  with patch.dict(os.environ,{'AI4I_V226_MODE':'off','AI4I_FULLBOOK_MODE':'off','AI4I_V226_PLANNER':'off'}):
   svc=Service(ai);svc.v226_ready=True
   with patch('sample_parser.checked_predict',return_value=r) as pred,patch('fullbook.compiler.runtime.from_raw',return_value={'status':'abstain'}),patch('fullbook.compiler.planner.experiment',return_value={'matching':{'answer':'B'}}) as planner:
    with contextlib.redirect_stdout(io.StringIO()):a=svc.solve(raw)
    planner.assert_not_called()
    with patch.dict(os.environ,{'AI4I_V226_PLANNER':'diagnostic'}),contextlib.redirect_stdout(io.StringIO()):b=svc.solve(raw)
    planner.assert_called_once()
    with patch.dict(os.environ,{'AI4I_V226_PLANNER':'diagnostic'}),patch('fullbook.compiler.planner.experiment',side_effect=RuntimeError),contextlib.redirect_stdout(io.StringIO()):c=svc.solve(raw)
    self.assertEqual(pred.call_count,3)
   for x in (a,b,c):x.pop('seconds')
   self.assertEqual(a,b);self.assertEqual(b,c);self.assertEqual(c['answer'],'C')
if __name__=='__main__':unittest.main(verbosity=2)
