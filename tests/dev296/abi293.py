"""Unchanged successful DEV2.9.3 dependency and historical-budget helpers."""


import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, time, traceback, zipfile

from pathlib import Path

SOURCE_SHA='506765fa6149b8ef42282583ca75e56887c563e0a9920b701444bc72f00fa9ad'

PRIOR_SHA='995d0820da20885e5d9485938d9a18cab13459684ed913754a65f57176b374a4'

PRIOR_SOURCE='4e3d2d21770c4f55162532cdc0a4aa25df6369e7a4f0893504675a17e1612571'

PROBE_SHA='925398757967d785db52db416cd0d07df36eb3525ff0ba2891934e095fb5f118'

BASE='garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0'

SCOPE='verified source-only replay; not FTReady runtime binding or production integration'

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()

def dump(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2))

def prior_data(p):
 if sha(p)!=PRIOR_SHA:raise ValueError('Unexpected prior ZIP bytes')
 with zipfile.ZipFile(p) as z:
  protocol=json.loads(z.read('protocol.json'));s=json.loads(z.read('summary.json'));h=json.loads(z.read('guard_health.json'));rows=[json.loads(x) for x in z.read('dev28_probes.jsonl').decode().splitlines() if x.strip()]
 if protocol.get('source_sha256')!=PRIOR_SOURCE or protocol.get('probe_sha256')!=PROBE_SHA or protocol.get('base')!=BASE or s.get('baseline_correct_total')!=54 or s.get('gate_pass') is not True or not s.get('dev28',{}).get('cpu_probe_pass') or not s.get('dev28',{}).get('abstention_pass') or len(rows)!=34 or len({r['id'] for r in rows})!=34:raise ValueError('Prior DEV2.8.2 QA not verified')
 b=h['budget'];r=b['dev28_reader']
 if not b['checkpoint_budget_pass'] or b['budgeted_elements']!=4812850752 or r['checkpoint_elements']!=558842882 or r['revision']!='ae6104df5b4d5cf9506c9689644306f675871643' or b['limit']!=7000000000:raise ValueError('Prior parameter audit mismatch')
 return {'scope':'historical report, no current baseline or reader loaded/recounted','source_sha256':PRIOR_SHA,'historical_baseline_correct':54,'historical_gpu':protocol.get('gpu'),'budget':b,'old_neural':[{'id':x['id'],'candidate':x['candidate'],'correct':x['correct'],'http_seconds':x['http_seconds'],'scores':x['report'].get('scores')} for x in rows if x['expected_selection']=='neural']}

def first_inventory(distributions):
 # Keep Python's first metadata match; record every duplicate for diagnosis.
 host={};all_versions={}
 for d in distributions:
  raw=d.metadata.get('Name')
  if not raw:continue
  name=raw.lower().replace('_','-').replace('.','-')
  host.setdefault(name,d.version)
  all_versions.setdefault(name,[]).append({'version':d.version,'location':str(d.locate_file(''))})
 return host,{n:v for n,v in all_versions.items() if len(v)>1}

def runtime_constraints(host,active):
 # Imported modules, not stale dist-info, are authoritative for binary ABI.
 from packaging.version import Version
 from packaging.specifiers import SpecifierSet
 version=Version(active['numpy']['version'])
 if tuple(active['python'][:2])>=(3,13) and version<Version('2.1'):
  raise RuntimeError('Actual imported NumPy is incompatible with Python >=3.13; use a clean Colab runtime. No packages changed.')
 if version not in SpecifierSet('>=1.17'):
  raise RuntimeError('Actual NumPy is below Transformers minimum')
 return {name:active[name]['version'] for name in ('numpy','torch')}

def protected_action(name,version,active):
 # A dry run can propose a wheel solely because stale metadata hides an
 # already importable version. Never install that wheel into our overlay.
 from packaging.version import Version
 return name in active and Version(str(active[name]['version']))==Version(str(version))

def isolated_dependencies(src,td,out):
 # No venv, ensurepip, apt or host package installation. Resolve against the host,
 # then install only the resolver's proposed changes into a private import overlay.
 import importlib.metadata as md
 from urllib.parse import urlsplit
 py=sys.executable;target=td/'python_deps';target.mkdir()
 env=dict(os.environ);env.pop('PYTHONHOME',None);env.pop('PYTHONPATH',None)
 env.update(PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_NO_INPUT='1')
 # Keep pip configuration/index selection, but disallow inherited destination flags.
 for k in ('PIP_TARGET','PIP_PREFIX','PIP_USER','PIP_ROOT','PIP_REQUIRE_VIRTUALENV','PIP_BREAK_SYSTEM_PACKAGES'):
  env.pop(k,None)
 def run_log(args,name):
  with (out/name).open('w') as f:
   proc=subprocess.Popen(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
   for line in proc.stdout:print(line,end='',flush=True);f.write(line);f.flush()
   if proc.wait():raise RuntimeError(name+' failed; see QA log')
 def norm(x):return x.lower().replace('_','-').replace('.','-')
 protected={'torch','torchvision','torchaudio','torchtext','triton','numpy','scipy','cuda-python','cuda-bindings','cuda-pathfinder','pytorch-triton'}
 def is_protected(name):return name in protected or name.startswith(('nvidia-','cuda-','pytorch-triton'))
 host,duplicates=first_inventory(md.distributions());dump(out/'host_packages.json',host);dump(out/'host_duplicate_metadata.json',duplicates)
 run_log([py,'-m','pip','--version'],'pip_version.log')
 # Inspect actual imports in a fresh worker with exactly the host Python.
 active_code="""import sys,json,numpy,torch
assert torch.cuda.is_available(), 'GPU torch unavailable'
x=torch.from_numpy(numpy.array([1.,2.],dtype=numpy.float32)).to('cuda')
assert float(x.sum().item())==3.0
print(json.dumps({'python':list(sys.version_info[:3]),'numpy':{'version':numpy.__version__,'path':numpy.__file__},'torch':{'version':str(torch.__version__),'path':torch.__file__},'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0)}))"""
 run_log([py,'-c',active_code],'host_gpu_check.log')
 active=json.loads((out/'host_gpu_check.log').read_text().splitlines()[-1]);dump(out/'host_active_imports.json',active)
 actual=runtime_constraints(host,active)
 plan=out/'dependency_plan.json'
 req=['-r',str(src/'deploy_v226/requirements-runtime.txt'),'transformers==4.57.6','safetensors>=0.4.3,<1','sentencepiece>=0.2,<1']
 constraints=td/'protected_constraints.txt';constraints.write_text(''.join(n+'=='+v+'\n' for n,v in sorted(actual.items())))
 shutil.copy2(constraints,out/'protected_constraints.txt')
 print('ACTIVE BINARY CONSTRAINTS',actual,flush=True)
 run_log([py,'-m','pip','install','--dry-run','--break-system-packages','--report',str(plan),'--only-binary=:all:','-c',str(constraints),*req],'dependency_resolve.log')
 proposals=json.loads(plan.read_text())['install'];pins=[];resolved={};skipped={}
 for item in proposals:
  name=norm(item['metadata']['name']);version=item['metadata']['version'];url=item['download_info']['url'];digest=(item['download_info'].get('archive_info',{}).get('hashes') or {}).get('sha256')
  if is_protected(name):
   if protected_action(name,version,active):skipped[name]=version;continue
   raise RuntimeError('Refusing to shadow host GPU/numeric package: '+name+' '+version)
  if name in resolved or urlsplit(url).scheme!='https' or not digest or len(digest)!=64:raise RuntimeError('Unexpected dependency artifact: '+name)
  pins.append(name+' @ '+url+' --hash=sha256:'+digest);resolved[name]=version
 if pins:
  lock=td/'resolved_requirements.txt';lock.write_text('\n'.join(pins)+'\n');shutil.copy2(lock,out/'resolved_requirements.txt')
  run_log([py,'-m','pip','install','--target',str(target),'--no-deps','--require-hashes','--only-binary=:all:','-r',str(lock)],'dependency_install.log')
 installed={norm(d.metadata['Name']):d.version for d in md.distributions(path=[str(target)]) if d.metadata.get('Name')}
 if installed!=resolved or any(is_protected(n) for n in installed):raise RuntimeError('Private dependency overlay inventory mismatch')
 dump(out/'dependency_overlay.json',{'mode':'pip_target_only','python':py,'host_modified_by_runner':False,'installed':installed,'protected_metadata':{n:v for n,v in host.items() if is_protected(n)},'active_binary_constraints':actual,'protected_proposals_not_installed':skipped})
 return py,target
