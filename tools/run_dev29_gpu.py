"""DEV2.9 sequential expert replay using the *existing verified* DEV2.8.2 runtime.
No Qwen warmup, no server, no new production overlay, no dependency updates.
Requires a successful historical base replay and its cached root. No silent fallback.
"""
import argparse,fcntl,hashlib,json,os,shutil,subprocess,sys,tempfile,time,traceback,zipfile
from pathlib import Path
PRIOR_SHA='4e3d2d21770c4f55162532cdc0a4aa25df6369e7a4f0893504675a17e1612571'
PROBE_SHA='925398757967d785db52db416cd0d07df36eb3525ff0ba2891934e095fb5f118'
BASE='garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--expected-source',required=True);ap.add_argument('--prior',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--work',type=Path,default=Path('/content/ai4i-dev211'));ap.add_argument('--models',nargs='+',choices=['bge','e5'],default=['bge','e5']);a=ap.parse_args()
 a.out.mkdir(parents=True,exist_ok=True)
 def stage(name,**kw):
  r={'stage':name,'time':time.strftime('%Y-%m-%dT%H:%M:%S%z'),**kw};dump(a.out/'stage.json',r)
  with (a.out/'stages.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
  print('STAGE',json.dumps(r),flush=True)
 stage('preflight');assert os.geteuid()==0 and sha(a.source)==a.expected_source and a.prior.is_file()
 assert len(set(a.models))==len(a.models),'duplicate model'
 a.work.mkdir(parents=True,exist_ok=True)
 lock=open('/content/ai4i-qa3.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 with zipfile.ZipFile(a.prior) as z:
  protocol=json.loads(z.read('protocol.json'));s=json.loads(z.read('summary.json'));h=json.loads(z.read('guard_health.json'))
  if protocol.get('source_sha256')!=PRIOR_SHA or protocol.get('probe_sha256')!=PROBE_SHA or protocol.get('base')!=BASE or s.get('baseline_correct_total')!=54 or s.get('gate_pass') is not True or not s.get('dev28',{}).get('cpu_probe_pass') or not s.get('dev28',{}).get('abstention_pass'):raise ValueError('prior report not verified DEV2.8.2 54/54')
  qwen=[json.loads(x) for x in z.read('dev28_probes.jsonl').decode().splitlines() if x.strip()]
  if len(qwen)!=34 or len({x['id'] for x in qwen})!=34:raise ValueError('prior probe rows')
  dump(a.out/'prior_comparison.json',{'source':str(a.prior),'sha256':sha(a.prior),'historical_baseline_correct':54,'historical_gpu':protocol.get('gpu'),'old_neural':[{'id':r['id'],'candidate':r['candidate'],'correct':r['correct'],'http_seconds':r['http_seconds'],'scores':r['report'].get('scores')} for r in qwen if r['expected_selection']=='neural'],'budget':h['budget'],'scope':'historical report, not new Qwen run'})
 gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version,memory.total','--format=csv,noheader'],text=True);(a.out/'gpu.txt').write_text(gpu)
 with tempfile.TemporaryDirectory(prefix='dev29-source-',dir=a.work) as td:
  src=Path(td)
  with zipfile.ZipFile(a.source) as z:
   for m in z.infolist():assert (src/m.filename).resolve().is_relative_to(src.resolve()),'unsafe archive'
   z.extractall(src)
  sys.path[:0]=[str(src/'tests/dev29'),str(src/'tools')]
  from run_dev28_gpu import mounts,env
  from prepare_dev29 import prepare
  from metrics import summarize
  from models import SPECS
  stage('verify_source');subprocess.run([sys.executable,src/'tools/verify_source.py'],check=True)
  assert sha(src/'tests/v282_semantic_cases.json')==PROBE_SHA
  manifest=json.loads((src/'overlay/production_manifest.json').read_text())
  stage('cache_check');root=None;status=[]
  for d in [a.work/'base',Path('/content/ai4i-guard14/base'),*sorted(a.work.glob('base-qa3-*'))]:
   r=d/'bundle/rootfs';m=d/'unpacked.ok'
   pinned=m.is_file() and m.read_text()==BASE and (r/'app/runtime').is_dir()
   mounted=pinned and any(subprocess.run(['mountpoint','-q',str(r/t)]).returncode==0 for t in ('dev','proc','sys','opt/nvidia-driver'))
   # Only reuse the exact DEV2.8.2 production bytes; never modify them.
   exact=pinned and not mounted and (r/'app/overlay/production_manifest.json').is_file() and sha(r/'app/overlay/production_manifest.json')==sha(src/'overlay/production_manifest.json') and (r/'app/image_app/service.py').is_file() and sha(r/'app/image_app/service.py')==sha(src/'image_app/service.py')
   status.append({'path':str(d),'pinned':pinned,'mounted':mounted,'exact':exact})
   if exact and root is None:root=r
  dump(a.out/'cache.json',status)
  if root is None:raise RuntimeError('No exact unmounted DEV2.8.2 runtime cache. Restore/run DEV2.8.2 first; no cache deleted.')
  stage('cache_reused',path=str(root))
  for rel,digest in manifest.items():
   if sha(root/'app/overlay'/rel)!=digest:raise ValueError('runtime overlay drift: '+rel)
  if not (root/'app/experimental_models/vimrc/snapshot_manifest.json').is_file():raise RuntimeError('Retained Vi-MRC snapshot missing in cached root')
  cases=json.loads((src/'tests/v282_semantic_cases.json').read_text())+json.loads((src/'tests/dev29/cases.json').read_text())
  assert len(cases)==58 and len({c['id'] for c in cases})==58
  dump(a.out/'protocol.json',{'source_sha256':sha(a.source),'prior_source_sha256':PRIOR_SHA,'base':BASE,'gpu':gpu,'models':a.models,'specs':SPECS,'production_manifest_sha256':sha(src/'overlay/production_manifest.json'),'probe_sha256':PROBE_SHA,'new_cases_sha256':sha(src/'tests/dev29/cases.json'),'cases':len(cases),'scope':'offline advisory; cached baseline historical; no Qwen launch; same-runtime source binding; no independent holdout','quality_gate':'old neural >=2/3 and new >=8/16 with zero wrong candidates/links, negative acceptance, CPU change or errors'})
  results={};failures={}
  # All temporary copies stay inside cached root; removed in finally, never alter app.
  with tempfile.TemporaryDirectory(prefix='dev29-',dir=root/'tmp') as rd:
   tmp=Path(rd);rel='/tmp/'+tmp.name;shutil.copytree(src/'tests/dev29',tmp/'code',ignore=shutil.ignore_patterns('cases.json','test_*.py','metrics.py','__pycache__'))
   (tmp/'input.jsonl').write_text(''.join(json.dumps({'id':c['id'],'raw':c['raw']},ensure_ascii=False)+'\n' for c in cases))
   # Test code/gold is copied separately, executed locally in CPU gate only and removed.
   shutil.copytree(src/'tests/dev29',tmp/'qa',ignore=shutil.ignore_patterns('__pycache__'));shutil.copy2(src/'tests/v282_semantic_cases.json',tmp/'qa/old_cases.json')
   with mounts(root):
    cmd=env(root,'control')
    stage('runtime_verify');subprocess.run(cmd+['python','-c','from ai4industry.runtime import ROOT; from release_v215 import check_runtime,check_overlay; from pathlib import Path; check_runtime(ROOT,Path("/app/epoch_2")); check_overlay(); import torch; assert torch.cuda.is_available()'],check=True)
    stage('cpu_contracts');test=subprocess.run(cmd+['CUDA_VISIBLE_DEVICES=','python',rel+'/qa/test_dev29.py'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(a.out/'cpu_contracts.log').write_text(test.stdout);print(test.stdout,flush=True);assert test.returncode==0,'DEV2.9 CPU contracts'
    shutil.rmtree(tmp/'qa')
    for key in ['lexical',*a.models]:
     stage('expert',key=key);local=tmp/key;local.mkdir();out=a.out/key;out.mkdir()
     try:
      args=cmd+['python',rel+'/code/worker.py','--key',key,'--input',rel+'/input.jsonl','--out',rel+'/'+key]
      if key!='lexical':
       snapshot=prepare(a.source.parent.parent/'model_cache',key);dest=tmp/'model';shutil.copytree(snapshot,dest);args+=['--model',rel+'/model']
      with (out/'worker.log').open('w') as f:
       proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
       try:
        for line in proc.stdout:print(line,end='',flush=True);f.write(line);f.flush()
        if proc.wait()!=0:raise RuntimeError('worker failed')
       finally:
        if proc.poll() is None:proc.terminate();proc.wait()
      audit=json.loads((local/'audit.json').read_text())
      if audit['budget']['budgeted_elements']!=h['budget']['budgeted_elements'] or audit['retained_reader']['checkpoint_elements']!=h['budget']['dev28_reader']['checkpoint_elements'] or audit['retained_reader']['revision']!=h['budget']['dev28_reader']['revision']:raise ValueError('runtime budget differs from DEV2.8.2 audit')
      rows=[json.loads(x) for x in (local/'rows.jsonl').read_text().splitlines() if x.strip()];results[key]=summarize(cases,rows,key);dump(out/'metrics.json',results[key])
     except Exception:
      failures[key]=traceback.format_exc();(out/'failure.txt').write_text(failures[key]);print(failures[key],flush=True)
     finally:
      for p in local.iterdir():shutil.copy2(p,out/p.name)
      if (tmp/'model').exists():shutil.rmtree(tmp/'model')
  complete=set(results)=={'lexical',*a.models} and not failures and all(not x['errors'] for x in results.values())
  passed=[k for k in a.models if k in results and results[k]['quality_gate']]
  summary={'experiment_complete':complete,'historical_baseline_correct':54,'historical_baseline_not_rerun':True,'models':results,'failures':failures,'quality_gate_passed_models':passed,'release_promotion':False,'production_modified':False,'scope':'offline expert replay, not production or independent holdout'}
  dump(a.out/'summary.json',summary);stage('completed');print('DEV29 SUMMARY',json.dumps({k:v for k,v in summary.items() if k!='models'},ensure_ascii=False),flush=True)
  return 0 if complete and passed else 2 if complete else 1
if __name__=='__main__':
 try:sys.exit(main())
 except Exception:
  traceback.print_exc()
  try:(Path(sys.argv[sys.argv.index('--out')+1])/'failure.txt').write_text(traceback.format_exc())
  except Exception:pass
  sys.exit(1)
