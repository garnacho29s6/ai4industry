"""Frozen raw-only prediction followed by separate scoring. No model, no tuning."""
import argparse,json,time,statistics,hashlib
from pathlib import Path
from collections import Counter,defaultdict

def rows(p):return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def predict(raw_path,out):
 from sample_parser import split_sample
 from fullbook.compiler.runtime import warmup,probe
 warmup(); seen=set()
 with open(out,'w') as f:
  for x in rows(raw_path):
   if set(x)!= {'id','raw'} or x['id'] in seen:raise ValueError('raw-only unique IDs required')
   seen.add(x['id']);start=time.perf_counter();error=None;r={}
   try:
    kind,stem,opts=split_sample(x['raw']);r=probe({'question':stem,'question_type':kind[1],'options':opts})
   except Exception as e:error=type(e).__name__
   m=r.get('matching') or {};answer=m.get('answer') if m.get('status')=='candidate' else None
   f.write(json.dumps({'id':x['id'],'candidate':answer,'formula_id':r.get('formula_id'),'contract_status':(r.get('contract_v31') or {}).get('status'),'error':error,'latency_ms':(time.perf_counter()-start)*1000},ensure_ascii=False)+'\n')
def score(pred_path,gold_path):
 p={x['id']:x for x in rows(pred_path)};g={x['id']:x for x in rows(gold_path)}
 if set(p)!=set(g):raise ValueError('ID mismatch')
 # Gold schema fields determined by handoff contract, not passed into prediction.
 totals=Counter(); groups=defaultdict(Counter);lat=[]
 for k,x in p.items():
  y=g[k];group=y.get('group',y.get('category','unknown'));c=groups[group];a=x['candidate'];abstain=y['expected_abstention'];correct=y['expected_labels']
  c['total']+=1;c['expected_abstention']+=int(abstain);lat.append(x['latency_ms'])
  if x['error']:c['error']+=1
  if a is None:c['abstain']+=1;c['correct_abstention']+=int(abstain)
  else:
   c['candidate']+=1
   if abstain:c['false_activation']+=1
   elif correct==[a] or correct==a:c['correct_candidate']+=1
   else:c['wrong_candidate']+=1
  if x['formula_id']:c['recognized']+=1
 for c in groups.values():totals.update(c)
 lat.sort();return {'totals':dict(totals),'groups':{k:dict(v) for k,v in groups.items()},'latency_ms':{'p50':statistics.median(lat),'p95':lat[int(.95*(len(lat)-1))],'p99':lat[int(.99*(len(lat)-1))],'max':max(lat)},'prediction_sha256':hashlib.sha256(Path(pred_path).read_bytes()).hexdigest(),'scope':'CPU candidate only; no baseline/GPU; no promotion'}
if __name__=='__main__':
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);a=s.add_parser('predict');a.add_argument('raw');a.add_argument('out');a=s.add_parser('score');a.add_argument('pred');a.add_argument('gold');x=p.parse_args()
 if x.cmd=='predict':predict(x.raw,x.out)
 else:print(json.dumps(score(x.pred,x.gold),ensure_ascii=False,indent=2))
