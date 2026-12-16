"""QA-only evidence capture + independent pretrained experts. Never changes answers."""
import json,math,os,re,time,unicodedata
from pathlib import Path
from .neural_verifier import digest,experiment as nli_experiment
REPOS={'semviqa':'SemViQA/tc-infoxlm-viwikifc','vimrc':'SemViQA/vi-mrc-large-viwikifc'}
WHEEL_SHA='d265c0008e9bc88892a35885a7c18a77143bf13e80b9ec89558bd61dac1f819f'

def capture(q,context,ctx,report):
 if os.getenv('AI4I_V226_EXPERTS','off')!='capture':return
 if q.get('question_type') not in ('single_choice','multi_answer','true_false') or len(context)>16000:return
 item=({**q,'options':dict(q['options'])},context,report)
 old=ctx.get('expert_input')
 if old is None:ctx['expert_input']=item
 elif old!=item:ctx['expert_conflict']=True

def export(baseline,ctx):
 if os.getenv('AI4I_V226_EXPERTS','off')!='capture' or not ctx or ctx.get('expert_conflict') or not ctx.get('expert_input'):return None
 if not baseline.get('valid') or baseline.get('method')=='calculation' or baseline.get('visual_tokens') or baseline.get('image_assets') or (baseline.get('v29') or {}).get('rule'):return None
 q,c,r=ctx['expert_input']
 # Only needed source-binding metadata. No gold, answer labels or benchmark IDs.
 return {'nli_input':(q,c,r),'binding':{'matched_blocks':sorted(ctx['binding'].get('matched_blocks',()))}}

def audit_snapshot(path,key,budget):
 from safetensors import safe_open
 p=Path(path);m=json.loads((p/'snapshot_manifest.json').read_text());files=m['files']
 if m['model']!=REPOS[key] or not re.fullmatch('[0-9a-f]{40}',m['revision']) or m.get('license')!='mit':raise ValueError('snapshot identity')
 if not {'config.json','model.safetensors'}<=set(files) or any(Path(k).name!=k or digest(p/k)!=v for k,v in files.items()) or files['model.safetensors']!=m['upstream_weight_sha256']:raise ValueError('snapshot checksum')
 with safe_open(str(p/'model.safetensors'),framework='pt',device='cpu') as f:n=sum(math.prod(f.get_slice(k).get_shape()) for k in f.keys())
 total=budget['budgeted_elements'];limit=min(budget['limit'],7_000_000_000)
 if not budget['checkpoint_budget_pass'] or type(total)is not int or not 0<n<=750_000_000 or total+n>limit:raise ValueError('parameter budget')
 return {'model':m['model'],'revision':m['revision'],'checkpoint_elements':n,'combined_elements':total+n,'limit':limit}

def load_strict(cls,path):
 kwargs={"local_files_only":True,"use_safetensors":True,"output_loading_info":True}
 if cls.__name__.startswith("AutoModel"):kwargs["trust_remote_code"]=False
 model,info=cls.from_pretrained(path,**kwargs)
 if any(info.get(k) for k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs')):raise ValueError('checkpoint architecture mismatch: '+str(info)[:350])
 return model.eval()

def device_model(obj):
 import torch
 obj.device='cuda' if torch.cuda.is_available() else 'cpu'
 if obj.device=='cuda':obj.model=obj.model.to(device='cuda',dtype=torch.float16)
 obj.audit['device']=obj.device
 obj.audit['loaded_parameters']=sum(p.numel() for p in obj.model.parameters())
 if obj.audit['loaded_parameters']>obj.audit['checkpoint_elements']:raise ValueError('loaded parameter mismatch')

def sem_prob(row):
 # Official SemViQA-TC card: NEI, SUPPORTED, REFUTED, in that order.
 if len(row)!=3:raise ValueError('SemViQA label count')
 return dict(neutral=row[0],entailment=row[1],contradiction=row[2])

def patch_sem_constructor(source):
 # Patch only the exact pinned wheel constructor, fail closed on any drift.
 old='AutoModel.from_pretrained(config.model_name)'
 if source.count(old)!=1:raise ValueError('SemViQA constructor drift')
 return source.replace(old,'AutoModel.from_config(_local_backbone_config(config.model_name))')

def local_backbone_config(path,repo):
 from transformers import AutoConfig
 p=Path(path);m=json.loads((p/'manifest.json').read_text())
 if repo!='microsoft/infoxlm-large' or m.get('repo')!=repo or not re.fullmatch('[0-9a-f]{40}',m.get('revision','')) or digest(p/'config.json')!=m.get('sha256'):raise ValueError('backbone config identity')
 c=AutoConfig.from_pretrained(str(p),local_files_only=True,trust_remote_code=False)
 if c.model_type!='xlm-roberta' or c.hidden_size!=1024 or c.num_hidden_layers!=24:raise ValueError('backbone architecture')
 return c

class SemVerifier:
 def __init__(self,path,budget,wheel,backbone=None):
  import importlib,zipfile,tempfile,sys,types
  from transformers import AutoTokenizer
  self.audit=audit_snapshot(path,'semviqa',budget)
  if digest(wheel)!=WHEEL_SHA:raise ValueError('SemViQA wheel checksum')
  # Import the official package model module without executing top-level pipeline
  # __init__ or installing/upgrading any dependency. Keep package-relative imports.
  self._package_dir=tempfile.TemporaryDirectory()
  root=Path(self._package_dir.name)
  with zipfile.ZipFile(wheel) as z:
   for name in z.namelist():
    if not name.startswith('semviqa/') or not name.endswith('.py'):continue
    target=root/name
    if not target.resolve().is_relative_to(root.resolve()):raise ValueError('unsafe wheel member')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name))
  for name,folder in [('semviqa',root/'semviqa'),('semviqa.tvc',root/'semviqa/tvc')]:
   if name in sys.modules:raise ValueError('unexpected preloaded SemViQA package')
   mod=types.ModuleType(name);mod.__path__=[str(folder)];mod.__package__=name;sys.modules[name]=mod
  if backbone is None:raise ValueError('local backbone config required')
  module_file=root/'semviqa/tvc/model.py'
  module_file.write_text(patch_sem_constructor(module_file.read_text()))
  mod=importlib.import_module('semviqa.tvc.model')
  mod._local_backbone_config=lambda repo:local_backbone_config(backbone,repo)
  self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
  self.model=load_strict(mod.ClaimModelForClassification,path)
  device_model(self)
 def score(self,pairs):
  import torch
  if not 1<=len(pairs)<=12:raise ValueError('pair budget')
  # Official input order is claim THEN evidence (opposite to NLI).
  left=[c for _,c in pairs];right=[e for e,_ in pairs]
  lengths=self.tokenizer(left,right,padding=False,truncation=False,return_token_type_ids=False)['input_ids']
  keep=[i for i,v in enumerate(lengths) if len(v)<=256];result=[None]*len(pairs)
  if not keep:return result
  enc=self.tokenizer([left[i] for i in keep],[right[i] for i in keep],padding=True,truncation=False,return_token_type_ids=False,return_tensors='pt')
  with torch.inference_mode():
   out=self.model(**{k:v.to(self.device) for k,v in enc.items()});logits=out['logits']
   for i,v in zip(keep,logits.float().softmax(-1).cpu().tolist()):result[i]=sem_prob(v)
  return result

def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().strip(' .,:;!?').split())
def exact_match(span,options):
 if not norm(span):return None
 hits=[k for k,v in options.items() if norm(v)==norm(span)]
 return hits[0] if len(hits)==1 else None

def best_span(start,end,offsets,sequence_ids,context,max_len=24):
 if not(len(start)==len(end)==len(offsets)==len(sequence_ids)):raise ValueError('span shape')
 if not all(math.isfinite(float(v)) for v in list(start)+list(end)):raise ValueError('nonfinite logits')
 allowed=[i for i,s in enumerate(sequence_ids) if s==1 and offsets[i][1]>offsets[i][0]]; aset=set(allowed);best=None
 for i in allowed:
  for j in range(i,min(i+max_len,len(end))):
   if j not in aset:break
   a,b=offsets[i][0],offsets[j][1]
   if not 0<=a<b<=len(context):continue
   score=float(start[i])+float(end[j]);cand=(score,a,b)
   if best is None or cand[0]>best[0]:best=cand
 if best is None:return None
 score,a,b=best
 return {'span':context[a:b],'start':a,'end':b,'score':score,'null_margin':score-float(start[0])-float(end[0])}

class Reader:
 def __init__(self,path,budget):
  from transformers import AutoTokenizer,AutoModelForQuestionAnswering
  self.audit=audit_snapshot(path,'vimrc',budget)
  self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False,use_fast=True)
  if not self.tokenizer.is_fast:raise ValueError('offset mapping requires fast tokenizer')
  self.model=load_strict(AutoModelForQuestionAnswering,path);device_model(self)
 def score(self,question,contexts):
  import torch
  if not 1<=len(contexts)<=4:raise ValueError('reader context budget')
  lengths=self.tokenizer([question]*len(contexts),contexts,padding=False,truncation=False)['input_ids']
  keep=[i for i,v in enumerate(lengths) if len(v)<=512];result=[None]*len(contexts)
  if not keep:return result
  retained=[contexts[i] for i in keep]
  enc=self.tokenizer([question]*len(retained),retained,padding=True,truncation=False,return_offsets_mapping=True,return_tensors='pt')
  offsets=enc.pop('offset_mapping').tolist()
  with torch.inference_mode():o=self.model(**{k:v.to(self.device) for k,v in enc.items()})
  for j,(s,e,off) in enumerate(zip(o.start_logits.float().cpu().tolist(),o.end_logits.float().cpu().tolist(),offsets)):
   result[keep[j]]=best_span(s,e,off,enc.sequence_ids(j),retained[j])
  return result

def read_candidate(raw,ctx,reader):
 from sample_parser import split_sample
 from canonical_v2253 import strip_metadata,layout
 from .neural_verifier import evidence_for
 from .choice_funnel import validate_candidate
 t=time.perf_counter();r={'automatic_answer_allowed':False,'candidate':None,'status':'abstain'}
 try:
  item=split_sample(raw)
  if not item or item[0][1]!='single_choice':return None
  _,stem,opts=item;q,context,report=ctx['nli_input']
  if q.get('question_type')!='single_choice' or q.get('options')!=opts or strip_metadata(q['question'],'single_choice')!=layout(stem):raise ValueError('context mismatch')
  if '?' not in stem or re.search(r'\b(?:không|sai|ngoại trừ|tính|tổng|tỷ số|tỉ số|hình|sơ đồ|bảng|đúng nhất|lớn nhất|nhỏ nhất)\b',stem,re.I):raise ValueError('not a direct lookup')
  pool={}
  for label,claim in opts.items():
   for k,v in evidence_for(label,claim,stem,context,report,ctx['binding']):pool.setdefault(k,v)
  ids=list(pool)[:4]
  if not ids:raise ValueError('no evidence')
  scores=reader.score(stem,[pool[k] for k in ids]);r.update(status='scored',spans=[{'source':k,**v} for k,v in zip(ids,scores) if v])
  if len(scores)!=len(ids):raise ValueError('reader batch length')
  # Conservative diagnostic: require exact match, positive null margin, no conflicting matched span.
  hits={exact_match(v['span'],opts) for v in scores if v and v['null_margin']>0};hits.discard(None)
  if len(hits)==1:
   candidate=validate_candidate(list(hits),item,q)
   if candidate:r['candidate']=candidate[0]
 except Exception as e:r['reason']=type(e).__name__+': '+str(e)[:200]
 finally:r['latency_ms']=round((time.perf_counter()-t)*1000,3)
 return r
