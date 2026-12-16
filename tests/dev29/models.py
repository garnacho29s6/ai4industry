"""Strict local inference. No remote code, no model download in worker."""
import hashlib,json,math,time
from pathlib import Path
SPECS={
'bge':{'repo':'BAAI/bge-reranker-v2-m3','revision':'995ec6ee29e8a96b27eee66c584c4340104ab8e5','license':'apache-2.0','sha256':'d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286','architecture':('xlm-roberta',1024,24),'cap':600_000_000},
'e5':{'repo':'intfloat/multilingual-e5-small','revision':'fd1525a9fd15316a2d503bf26ab031a61d056e98','license':'mit','sha256':'1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477','architecture':('bert',384,12),'cap':130_000_000}}
FILES=frozenset(('config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','sentencepiece.bpe.model','sentencepiece.model','spm.model','vocab.json','merges.txt','added_tokens.json'))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def snapshot_audit(path,key):
 from safetensors import safe_open
 p=Path(path);s=SPECS[key];m=json.loads((p/'snapshot_manifest.json').read_text());files=m['files']
 if any(m.get(k)!=s[k] for k in ('repo','revision','license','sha256')):raise ValueError('snapshot identity')
 if not {'config.json','model.safetensors','tokenizer_config.json'}<=set(files)<=FILES:raise ValueError('snapshot inventory')
 if files['model.safetensors']!=s['sha256'] or any(sha(p/k)!=v for k,v in files.items()):raise ValueError('snapshot checksum')
 if set(x.name for x in p.iterdir())!=set(files)|{'snapshot_manifest.json'}:raise ValueError('unlisted snapshot files')
 c=json.loads((p/'config.json').read_text())
 if (c.get('model_type'),c.get('hidden_size'),c.get('num_hidden_layers'))!=s['architecture'] or c.get('auto_map'):raise ValueError('model architecture')
 with safe_open(str(p/'model.safetensors'),framework='pt',device='cpu') as f:n=sum(math.prod(f.get_slice(k).get_shape()) for k in f.keys())
 if not 0<n<=s['cap']:raise ValueError('checkpoint count')
 return {'model':s['repo'],'revision':s['revision'],'license':s['license'],'checkpoint_elements':n,'weight_sha256':s['sha256']}
def mean_pool(hidden,attention_mask):
 import torch.nn.functional as F
 mask=attention_mask.unsqueeze(-1)
 return F.normalize((hidden.float()*mask).sum(1)/mask.sum(1).clamp_min(1),p=2,dim=1)

class Encoder:
 def __init__(self,path,key,budget,reader_elements):
  import torch
  from transformers import AutoTokenizer,AutoModel,AutoModelForSequenceClassification
  self.key=key;self.audit=snapshot_audit(path,key);self.device='cuda'
  total=budget['budgeted_elements']+reader_elements+self.audit['checkpoint_elements'];limit=min(budget['limit'],7_000_000_000)
  if not budget['checkpoint_budget_pass'] or total>limit:raise ValueError('server parameter budget')
  if not torch.cuda.is_available():raise RuntimeError('CUDA required')
  t=time.perf_counter();self.tokenizer=AutoTokenizer.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
  cls=AutoModelForSequenceClassification if key=='bge' else AutoModel
  kw={'add_pooling_layer':False} if key=='e5' else {}
  self.model,info=cls.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,use_safetensors=True,output_loading_info=True,**kw)
  # E5 average pooling intentionally does not load BERT's unused pooler.
  unexpected=set(info.get('unexpected_keys',[]));allowed={'pooler.dense.weight','pooler.dense.bias','bert.pooler.dense.weight','bert.pooler.dense.bias'} if key=='e5' else set()
  if unexpected-allowed or any(info.get(k) for k in ('missing_keys','mismatched_keys','error_msgs')):raise ValueError('weight loading mismatch: '+str(info)[:500])
  self.model=self.model.eval().to(device='cuda',dtype=torch.float16)
  n=sum(p.numel() for p in self.model.parameters())
  if n>self.audit['checkpoint_elements']:raise ValueError('loaded parameter count')
  self.audit.update(device='cuda',dtype='float16',loaded_parameters=n,combined_with_reader=total,combined_without_reader=total-reader_elements,limit=limit,load_ms=(time.perf_counter()-t)*1000,ignored_pooler=sorted(unexpected))
 def score(self,query,cards):
  import torch
  if not 2<=len(cards)<=24:raise ValueError('pair budget')
  if self.key=='bge':
   inp=self.tokenizer([query]*len(cards),cards,padding=True,truncation=False,return_tensors='pt')
  else:
   inp=self.tokenizer(['query: '+query]+['passage: '+x for x in cards],padding=True,truncation=False,return_tensors='pt')
  if inp['input_ids'].shape[1]>256:raise ValueError('token budget')
  inp={k:v.to('cuda') for k,v in inp.items()}
  with torch.inference_mode():
   if self.key=='bge':
    logits=self.model(**inp).logits.float()
    if logits.shape!=(len(cards),1):raise ValueError('unexpected reranker logits')
    res=logits[:,0]
   else:
    h=self.model(**inp).last_hidden_state;emb=mean_pool(h,inp['attention_mask'])
    res=emb[1:]@emb[0]
  return res.cpu().tolist()
