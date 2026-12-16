"""CPU-only unified planner QA and pinned GPU ranking replay; no new model loads."""
import argparse,hashlib,json,os,statistics,subprocess,sys,time,traceback,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PATHS=('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tests/dev297','tests/dev298','tests/dev299','tests/dev299p','tools')
for x in PATHS:sys.path.insert(0,str(ROOT/x))
from audit296 import audit
from global296 import catalogue,fingerprint
from unified299p import UnifiedPlanner
from fixtures299p import fixtures as f299,raw as r299,tf
from fixtures298 import fixtures as f298,raw as r298
from language299p import EDGES
from eval295 import sweep_cases,read_challenge
from replay import read_cases
from fullbook.compiler.universal_reasoner import Engine
from replay298 import load_prior,CATALOGUE_SHA
from eval296 import probes
from abi293 import prior_data
from models import SPECS
FRESH_SHA='a317f02d66dd5452831e00acc5c6c2ac43e101f73e4b1c801dcb02fb3defdeac'

def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def jread(z,n):return json.loads(z.read(n))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(vals):return {'n':len(vals),'p50_ms':statistics.median(vals),'max_ms':max(vals)}
def run(a):
 out=a.out;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/x) for x in PATHS),CUDA_VISIBLE_DEVICES='',PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2');env.pop('PYTHONHOME',None)
 def task(p,args,name):
  print('STAGE',name,flush=True)
  with (out/(name+'.log')).open('w') as f:
   proc=subprocess.Popen([sys.executable,str(p),*map(str,args)],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   for line in proc.stdout:print(line,end='',flush=True);f.write(line)
  if proc.wait()!=0:raise RuntimeError(name+' failed')
 task(ROOT/'tools/verify_source.py',[],'source')
 for script,name in [(HERE/'test_dev299p.py','contracts'),(ROOT/'tests/dev299/test_dev299.py','contracts299k'),(ROOT/'tests/dev298/test_dev298.py','contracts298'),(ROOT/'tests/dev297/test_dev297.py','contracts297'),(ROOT/'tests/test_v226_guarded.py','guarded_calc'),(ROOT/'tests/test_v226_fast_path.py','fast_path'),(ROOT/'tests/test_v226_semantic_claim.py','semantic_claim'),(ROOT/'tests/test_v227_universal.py','universal')]:task(script,[],name)
 print('STAGE pinned_reports',flush=True)
 ar,_,_,inv,kb,b=audit();cards=catalogue(ar);p=UnifiedPlanner(cards);h=p.p.hybrid;assert fingerprint(cards)==CATALOGUE_SHA
 ranks,prior,vectors,audits=load_prior(a.prior,cards);base=prior_data(a.base)['budget'];fs=f298(p.p.compiler.v);new=f299(p.v)
 if sha(a.fresh)!=FRESH_SHA:raise ValueError('fresh GPU report identity')
 with zipfile.ZipFile(a.fresh) as z:
  assert jread(z,'exit_status.json')['exit_status']==0;fresh=jread(z,'fresh_summary.json');assert fresh['experiment_complete'] and not fresh['release_promotion']
  dense=jread(z,'e5/ranks.json');bge=jread(z,'bge/ranks.json');old={r['id']:r for r in jread(z,'fresh_proofs.json')};fresh_audits={k:jread(z,k+'/audit.json') for k in ('e5','bge')}
 assert set(dense)==set(old)=={c['id'] for c in fs};assert set(bge)=={i for i,r in dense.items() if r['navigation']['bge_requested']};assert len(bge)==75
 # Exact historical checkpoint accounting; earlier workers included upper cap for other encoder.
 counts={'baseline':base['budgeted_elements'],'vimrc':base['dev28_reader']['checkpoint_elements']}
 for name in ('e5','bge'):
  x=fresh_audits[name];spec=SPECS[name];y=audits[name]
  assert (x['model'],x['revision'],x['weight_sha256'])==(spec['repo'],spec['revision'],spec['sha256']) and x['checkpoint_elements']==y['checkpoint_elements'] and x['catalogue_sha256']==CATALOGUE_SHA and x['device']=='cuda' and not x['automatic_answer_allowed']
  n=x['checkpoint_elements'];counts[name]=n;other='bge' if name=='e5' else 'e5';assert x['combined_without_reader']==counts['baseline']+n and x['combined_with_reader']==counts['baseline']+n+counts['vimrc']+SPECS[other]['cap']
 exact=sum(counts.values());budget={'components_checkpoint_elements':counts,'historical_sum':exact,'historical_headroom':7_000_000_000-exact,'limit':7_000_000_000,'exact_historical_sum_below_limit':exact<=7_000_000_000,'previous_report_totals_include_other_encoder_cap':True,'worst_reserved_both_caps':counts['baseline']+counts['vimrc']+sum(s['cap'] for s in SPECS.values()),'scope':'historical checkpoint audit only; no joint-resident GPU run; client OCR rule not resolved'};dump(out/'parameter_audit.json',budget)
 print('STAGE unified_replay',flush=True)
 proof_rows=[];old_correct=0;meta_correct=0;direct_correct=0;old10=new10=old24=new24=0;all_ids=set();lat=[];newlat=[];calls=0;meta_only=[];pool_sizes=[]
 for c in fs:
  i=c['id'];q=r298(c);x=dense[i];orig=h.candidates(x['lex'],x['dense'],lambda _:bge[i] if i in bge else []) if i in bge else h.candidates(x['lex'],x['dense']);assert orig['pool']==old[i]['navigation']['pool'] and old[i]['record']==c['record'] and old[i]['result']['query']==c['stem'];assert old[i]['result']['automatic_answer_allowed'] is False
  bind={'matched_blocks':frozenset(c['blocks'])};direct=p.evaluate(q,bind,retrieval=True);restricted=p.evaluate(q,bind,pool=orig['pool']);m=p.metadata_index.lexical(c['stem'],k=24);mids=[k for k,_ in m];union=list(dict.fromkeys(orig['pool']+mids));pool_sizes.append(len(union));enriched=p.evaluate(q,bind,pool=union);old_correct+=restricted['candidate']=='A';meta_correct+=enriched['candidate']=='A';direct_correct+=direct['candidate']=='A';assert restricted['candidate']==old[i]['result']['candidate'];assert direct['candidate']=='A' and enriched['candidate']=='A' and direct['structured_ids']==[c['record']]
  if restricted['candidate'] is None:meta_only.append(i)
  calls+=direct['model_calls'];all_ids.update(direct['structured_ids']);lat.append(direct['latency_ms']);old10+=c['record'] in {k for k,_ in x['lex'][:10]};new10+=c['record'] in set(mids[:10]);old24+=c['record'] in {k for k,_ in x['lex'][:24]};new24+=c['record'] in set(mids)
  proof_rows.append({'id':i,'record':c['record'],'stem':c['stem'],'historical_gpu_candidate':old[i]['result']['candidate'],'original_pool':orig['pool'],'metadata_rank24':m,'protected_union':union,'restricted_replay':restricted,'metadata_replay':enriched,'structured_direct':direct})
 assert (old_correct,meta_correct,direct_correct,calls)==(112,121,121,0)
 dump(out/'dev298_replay.json',proof_rows)
 new_rows=[];new10b=new10m=new24b=new24m=0
 for c in new:
  q=r299(c);bind={'matched_blocks':c['blocks']};res=p.evaluate(q,bind,retrieval=True);assert res['candidate']=='A' and res['structured_ids']==[c['record']] and res['model_calls']==0
  orig=h.index.lexical(c['stem'],k=24);meta=p.metadata_index.lexical(c['stem'],k=24);oldids=[k for k,_ in orig];mids=[k for k,_ in meta];new10b+=c['record'] in oldids[:10];new10m+=c['record'] in mids[:10];new24b+=c['record'] in oldids;new24m+=c['record'] in mids
  rr=p.evaluate(q,bind,pool=mids);assert rr['candidate']=='A';all_ids.update(res['structured_ids']);newlat.append(res['latency_ms']);new_rows.append({'fixture':c,'direct':res,'metadata_rank24':meta,'metadata_verified':rr})
 dump(out/'new_natural_facts.json',new_rows)
 legacy=[];legacy_counts={};legacy_time=[]
 for g,cs in [('historical58',read_cases()),('challenge48',read_challenge()),('sweep42',sweep_cases(Engine(kb),inv))]:
  correct=0
  for c in cs:
   r=p.evaluate(c['raw'],b);assert r['candidate']==c['answer'] and r['automatic_answer_allowed'] is False,(g,c['id'],r);correct+=1;all_ids.update(r.get('structured_ids',[]));legacy.append({'id':c['id'],'group':g,'expected':c['answer'],'report':r});legacy_time.append(r['latency_ms'])
  legacy_counts[g]=correct
 dump(out/'legacy_regressions.json',legacy)
 assert all_ids=={k for k in p.index.ids if k.startswith('facts:')}
 edges=[];relids=set()
 for s,*_ in EDGES:
  for phrase,expected in [(s,'A'),('Không đúng rằng ('+s+')','B')]:
   r=p.evaluate(tf(phrase),b);assert r['candidate']==expected;relids.update(r['structured_ids']);edges.append({'raw':tf(phrase),'expected':expected,'report':r})
 assert relids=={k for k in p.index.ids if k.startswith('relationships:')};dump(out/'logic_proofs.json',edges)
 # Separate original 54 queries: metadata BM25 gains/losses, unchanged original rank pools.
 re54=[];cnt={g:{'n':0,'old_bm25_hit10':0,'metadata_hit10':0,'old_protected_hit':0,'metadata_union_hit':0} for g in ('all','direct','paraphrase')}
 for q in probes():
  i=q['id'];lex=ranks['bm25'][i];den=ranks['e5'][i];nav=h.candidates(lex,den,lambda _:ranks['bge'][i]);meta=p.metadata_index.lexical(q['query'],k=24);ids=[k for k,_ in meta];g=set(q['gold']);union=set(nav['pool'])|set(ids);row={'id':i,'suite':q['suite'],'old_bm25_hit10':bool(g&{k for k,_ in lex[:10]}),'metadata_hit10':bool(g&set(ids[:10])),'old_protected_hit':bool(g&set(nav['pool'])),'metadata_union_hit':bool(g&union)};re54.append(row)
  for group in ('all',q['suite']):
   cnt[group]['n']+=1
   for k in ('old_bm25_hit10','metadata_hit10','old_protected_hit','metadata_union_hit'):cnt[group][k]+=row[k]
 dump(out/'global54_metadata_replay.json',re54)
 dump(out/'metadata_catalogue.json',p.metadata_cards)
 dump(out/'structured_catalogue.json',{'ids':sorted(p.index.ids),'original_catalogue_sha256':CATALOGUE_SHA,'metadata_catalogue_sha256':fingerprint(p.metadata_cards),'metadata_changed_records':232,'requires_reembedding_for_new_dense_vectors':True,'automatic_answer_allowed':False})
 summary={'scope':'same-author source-led grammar tests and pinned GPU ranking replay; no new GPU inference, no independent holdout or FTReady runtime proof','facts_natural_language_reachability':len(all_ids),'new_facts':len(new),'relations_natural_language_reachability':len(relids),'relation_tf_probes':len(edges),'legacy_regression':legacy_counts,'dev298':{'n':len(fs),'original_gpu_replayed':old_correct,'metadata_union_verified':meta_correct,'structured_direct':direct_correct,'wrong':0,'recovered':meta_only,'direct_calls':calls,'direct_latency':stats(lat),'original_bm25_hit10':old10,'metadata_bm25_hit10':new10,'original_bm25_hit24':old24,'metadata_bm25_hit24':new24,'protected_pool_median':statistics.median(pool_sizes),'protected_pool_max':max(pool_sizes)},'dev299':{'n':len(new),'direct_correct':len(new),'metadata_verified':len(new),'wrong':0,'direct_latency':stats(newlat),'original_bm25_hit10':new10b,'metadata_bm25_hit10':new10m,'original_bm25_hit24':new24b,'metadata_bm25_hit24':new24m},'global54':cnt,'catalogue_count':len(cards),'catalogue_sha256':CATALOGUE_SHA,'metadata_catalogue_sha256':fingerprint(p.metadata_cards),'historical_budget':budget,'automatic_answer_authorizations':0,'production_modified':False,'gpu_inference':False,'release_promotion':False,'gate_pass':True}
 dump(out/'summary.json',summary);print('DEV299P SUMMARY',json.dumps(summary,ensure_ascii=False),flush=True);return 0
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--fresh',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 try:raise SystemExit(run(a))
 except Exception:
  a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());traceback.print_exc();raise SystemExit(1)
