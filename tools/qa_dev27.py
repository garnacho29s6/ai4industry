"""Standalone CPU QA for DEV2.7, never consumes benchmark or holdout data."""
import argparse,hashlib,json,os,subprocess,sys,time,zipfile,tempfile,statistics
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--require-backends',action='store_true');p.add_argument('--install-deps',action='store_true');p.add_argument('--latest-regression',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='dev27-') as d:
  root=Path(d)
  with zipfile.ZipFile(a.source) as z:
   for n in z.namelist():
    if not (root/n).resolve().is_relative_to(root.resolve()):raise ValueError('unsafe ZIP path')
   z.extractall(root)
  env={**os.environ,'PYTHONPATH':str(root/'overlay')+os.pathsep+str(root/'image_app'),'AI4I_V227_SHADOW':'off','CUDA_VISIBLE_DEVICES':''}
  codes={}
  if a.install_deps:
   proc=subprocess.run([sys.executable,'-m','pip','install','-q','-r',str(root/'deploy_v226/requirements-runtime.txt'),'-r',str(root/'deploy_v226/requirements-qa.txt')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   (a.out/'dependencies.log').write_text(proc.stdout);print(proc.stdout,flush=True);codes['dependencies']=proc.returncode
  tasks=[('verify_source',['tools/verify_source.py']),('universal',['tests/test_v227_universal.py'])]
  if a.latest_regression:
   tasks.extend((name,[f'tests/{name}.py']) for name in ('test_v226_fast_path','test_v226_semantic_claim','test_v226_claims','test_v226_guarded'))
  for name,args in tasks:
   if any(v!=0 for v in codes.values()):break
   proc=subprocess.run([sys.executable,*args],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(a.out/(name+'.log')).write_text(proc.stdout);print(proc.stdout,flush=True);codes[name]=proc.returncode
   if proc.returncode:break
  script='''import json,importlib.util,time,statistics
from fullbook.compiler.universal_knowledge import knowledge,mine_paragraphs
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.universal_ir import NumericClaim
from fullbook.compiler.constraints import State
from fullbook.bridge import blocks
k=knowledge();engine=Engine(k);binding={'matched_blocks':set(blocks()),'matched_assets':set()};times=[];states={}
from fullbook.compiler.universal_knowledge import eligible
for r in k.rows.values():
 if r.kind!='facts' or r.quantity is None or not eligible(r,binding) or len(k.properties[(r.entity,r.attribute,r.scope)])!=1:continue
 t=time.perf_counter();out=engine.evaluate(NumericClaim(r.entity,r.attribute,r.scope,r.relation,r.quantity),binding,{**{x:State.PASS for x in r.conditions},**{x:State.FAIL for x in r.exceptions}});times.append((time.perf_counter()-t)*1000);states[out['state']]=states.get(out['state'],0)+1
print(json.dumps({'inventory':k.inventory(),'paragraph_candidates':len(mine_paragraphs()),'typed_fixture_states':states,'typed_fixture_p50_ms':statistics.median(times) if times else None,'backends':{x:importlib.util.find_spec(x) is not None for x in ('pint','z3','networkx','pydantic')},'scope':'source-led typed fixtures; simulated binding, caller-supplied conditions; not independent accuracy'}))'''
  result={}
  if all(v==0 for v in codes.values()) and all(name in codes for name,_ in tasks):
   proc=subprocess.run([sys.executable,'-c',script],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(a.out/'inventory.log').write_text(proc.stdout);codes['inventory']=proc.returncode
   if proc.returncode==0:result=json.loads(proc.stdout.splitlines()[-1])
  passed=all(name in codes for name,_ in tasks) and 'inventory' in codes and all(v==0 for v in codes.values()) and (not a.require_backends or all(result.get('backends',{}).get(k) for k in ('pint','z3')))
  report={'source':a.source.name,'source_sha256':hashlib.sha256(a.source.read_bytes()).hexdigest(),'codes':codes,'cpu_gate_pass':passed,'native_gpu_tested':False,'automatic_answer_allowed':False,**result};(a.out/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2));return 0 if passed else 2
if __name__=='__main__':raise SystemExit(main())
