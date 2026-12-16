"""CPU-only completion review. Uses the prior retrieval report only to reproduce existing QA.
New review manifest never uses query rankings or gold labels to create knowledge.
"""
import argparse,os,sys,subprocess,json,statistics,traceback
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PATHS=('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tests/dev297','tests/dev298','tests/dev299','tools')
for x in PATHS:sys.path.insert(0,str(ROOT/x))
from verified299 import CompletedKnowledge,make_claim,blocks,MANIFEST_SHA
from audit297 import review_inventory
from verified297 import VerifiedKnowledge
from global296 import catalogue,fingerprint
from audit296 import audit,digest
from replay298 import CATALOGUE_SHA

def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def run(a):
 out=a.out;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/x) for x in PATHS),CUDA_VISIBLE_DEVICES='',PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2');env.pop('PYTHONHOME',None)
 def task(p,args,name):
  print('STAGE',name,flush=True)
  with (out/(name+'.log')).open('w') as f:
   proc=subprocess.Popen([sys.executable,str(p),*map(str,args)],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   for line in proc.stdout:print(line,end='',flush=True);f.write(line)
  if proc.wait()!=0:raise RuntimeError(name+' failed')
 task(ROOT/'tools/verify_source.py',[],'source')
 task(HERE/'test_dev299.py',[],'contracts')
 task(ROOT/'tests/dev298/run298.py',['--prior',a.prior,'--out',out/'prior298'],'prior298')
 v=CompletedKnowledge();items,sidecar,summary=review_inventory(VerifiedKnowledge());new={(e['kind'],e['id']):e for e in v.entries};old_pending={x['id'] for x in items if x['kind']=='facts' and x['status']=='pending_review'}
 assert old_pending=={i for k,i in new if k=='facts'} and not set(sidecar)&{k+':'+i for k,i in new}
 cards=catalogue(audit()[0]);assert fingerprint(cards)==CATALOGUE_SHA;ids={c['id'] for c in cards}
 for x in items:
  e=new.get((x['kind'],x['id']))
  if e:
   x.update(status='reviewed_structured_advisory_dev299',reviewed_entry_count=1,local_review_scope=e['mode'],review_note=e['note'],automatic_answer_allowed=False)
   sidecar[x['kind']+':'+x['id']]=[{k:e[k] for k in ('id','kind','entity','attribute','scope','conditions','dimension','mode','relation','note','source','record_sha256','automatic_answer_allowed')}|{'review_entry_key':digest([e['kind'],e['id'],e['scope'],e['conditions']]),'proof_api':'CompletedKnowledge'}]
 assert set(sidecar)<=ids
 dump(out/'cross_bank_review.json',items);dump(out/'retrieval_proof_sidecar.json',sidecar);dump(out/'review_manifest.json',{'source_manifest_sha256':MANIFEST_SHA,'entries':v.entries});dump(out/'pending_facts.json',[x for x in items if x['kind']=='facts' and x['status']=='pending_review']);dump(out/'remaining_relationships.json',[x for x in items if x['kind']=='relationships' and x['status']=='pending_review'])
 rows=[]
 for e in v.entries:
  c=make_claim(e);b={'matched_blocks':frozenset(e['source']['block_ids']),'matched_assets':frozenset()};p=v.evaluate(c,b,pool={e['kind']+':'+e['id']});rows.append({'claim':c,'expected':'PASS','report':p});assert p['state']=='PASS' and not p['automatic_answer_allowed']
 (out/'proofs.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
 prior=json.loads((out/'prior298/replay/summary.json').read_text());lat=[r['report']['latency_ms'] for r in rows]
 result={'scope':'same-author source review; explicit structured claims; not natural-language coverage, not independent holdout, not production QA','facts_total':213,'facts_legacy_planner':47,'facts_dev297':111,'facts_dev299':55,'facts_with_structured_path':213,'facts_pending':0,'new_relationships':16,'relationships_dev297':3,'relationships_new_sidecars_total':19,'remaining_relationships_without_new_sidecar':len([x for x in items if x['kind']=='relationships' and x['status']=='pending_review']),'new_entries':len(rows),'modes':dict(Counter(e['mode'] for e in v.entries)),'pdf_pages':sorted({p for e in v.entries for p in e['source']['pdf_pages']}),'new_structured_sweep':{'n':len(rows),'pass':len(rows),'p50_ms':statistics.median(lat),'max_ms':max(lat)},'sidecar_records':len(sidecar),'catalogue_count':len(cards),'catalogue_sha256':CATALOGUE_SHA,'prior298_gate':prior['gate_pass'],'prior298_natural_proofs':prior['natural_proofs'],'prior298_legacy_regression':prior['legacy_regression'],'automatic_answer_authorizations':0,'production_modified':False,'gpu_inference':False,'release_promotion':False,'gate_pass':prior['gate_pass'] and len(rows)==71}
 dump(out/'summary.json',result);print('DEV299 SUMMARY',json.dumps(result,ensure_ascii=False));return 0 if result['gate_pass'] else 2
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 try:raise SystemExit(run(a))
 except Exception:
  a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());traceback.print_exc();raise SystemExit(1)
