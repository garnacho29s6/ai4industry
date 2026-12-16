"""DEV2.1.4 Colab x86_64 chroot GPU QA on pinned base; never publishes images.
Run on GPU runtime only. Separate fresh cache by default. Optional explicit reuse of prior
DEV2.1 root (the local cached root is updated, not the published image). Evaluation answers never enter the HTTP inference request.
"""
import argparse,contextlib,fcntl,traceback,tempfile,hashlib,json,os,platform,re,shutil,signal,socket,statistics,subprocess,sys,time,zipfile
from pathlib import Path
from urllib.request import Request,urlopen
BASE='garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0'

def run(cmd,**kw):return subprocess.run([str(x) for x in cmd],check=True,**kw)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def request(port,path,body=None,timeout=120):
    r=Request(f'http://127.0.0.1:{port}'+path,data=None if body is None else json.dumps(body,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
    with urlopen(r,timeout=timeout) as f:return json.loads(f.read())
@contextlib.contextmanager
def mounts(root):
    own=[]
    try:
        for source,target in [('/dev','dev'),('/proc','proc'),('/sys','sys'),('/usr/lib64-nvidia','opt/nvidia-driver')]:
            dst=root/target;dst.mkdir(parents=True,exist_ok=True)
            if subprocess.run(['mountpoint','-q',str(dst)]).returncode==0:raise RuntimeError(f'Existing mount: {dst}; stop prior QA first')
            run(['mount','--bind',source,dst]);own.append(dst)
        yield
    finally:
        for dst in reversed(own):run(['umount',dst])
def env(root,mode):
    return ['chroot',str(root),'/usr/bin/env','LD_LIBRARY_PATH=/opt/nvidia-driver','CC=/usr/bin/gcc','TRITON_LIBCUDA_PATH=/opt/nvidia-driver','PYTHONPATH=/app/runtime:/app/overlay:/app/image_app','AI4I_ADAPTER=/app/epoch_2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_DATASETS_OFFLINE=1','HF_HUB_DISABLE_TELEMETRY=1','TOKENIZERS_PARALLELISM=false','OMP_THREAD_LIMIT=2','PYTHONUNBUFFERED=1','AI4I_FULLBOOK_MODE=shadow','AI4I_V226_MODE=guard','AI4I_V226_PLANNER=off','AI4I_V226_TEXT_MODE=assist','AI4I_V226_TEXT_RANK=contrastive','AI4I_V226_TEXT_PROOF=off','AI4I_V226_CHOICE='+('compare' if mode=='compare' else 'off')]
def stop(p):
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGTERM)
        try:p.wait(30)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--work',type=Path,default=Path('/content/ai4i-dev211'));ap.add_argument('--out',type=Path,required=True);ap.add_argument('--reuse-dev21',action='store_true');ap.add_argument('--port',type=int,default=19011);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    def stage(name, **extra):
        record={'stage':name,'time':time.strftime('%Y-%m-%dT%H:%M:%S%z'),**extra}
        (a.out/'stage.json').write_text(json.dumps(record,indent=2))
        with (a.out/'stages.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
        print('STAGE',json.dumps(record),flush=True)
    stage('preflight')
    assert platform.machine()=='x86_64' and os.geteuid()==0
    assert (Path('/usr/lib64-nvidia')/'libcuda.so.1').exists(),'Colab GPU driver missing; select GPU runtime'
    gpu=run(['nvidia-smi','--query-gpu=name,driver_version,memory.total','--format=csv,noheader'],stdout=subprocess.PIPE,text=True).stdout
    (a.out/'gpu.txt').write_text(gpu);a.work.mkdir(parents=True,exist_ok=True)
    # This lock prevents overlapping QA3 runners. Prior QA versions are checked by mount status below.
    lock=open('/content/ai4i-qa3.lock','a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('Another QA3 runner is active; stop it before starting a new one')
    stage('port_check',requested_port=a.port)
    with socket.socket() as s:
        try:s.bind(('127.0.0.1',a.port))
        except OSError:
            s.close()
            with socket.socket() as spare:
                spare.bind(('127.0.0.1',0));a.port=spare.getsockname()[1]
    stage('tool_check',port=a.port)
    if not all(shutil.which(x) for x in ('skopeo','umoci','node')):
        run(['apt-get','update','-qq']);run(['apt-get','install','-y','-qq','skopeo','umoci','nodejs'])
    stage('source_extract',source_sha256=sha(a.source))
    src=Path(tempfile.mkdtemp(prefix='qa3-source-',dir=a.work))
    with zipfile.ZipFile(a.source) as z:
        for i in z.infolist():assert (src/i.filename).resolve().is_relative_to(src.resolve()),'Unsafe archive'
        z.extractall(src)
    stage('verify_source')
    run([sys.executable,src/'tools/verify_source.py'])
    stage('cache_check')
    candidates=[a.work/'base',Path('/content/ai4i-guard14/base')]+sorted(a.work.glob('base-qa3-*'))
    if a.reuse_dev21:candidates=[candidates[1],candidates[0],*candidates[2:]]
    cache_status=[];base_dir=None
    for candidate in candidates:
        r=candidate/'bundle/rootfs';marker=candidate/'unpacked.ok'
        complete=marker.is_file() and marker.read_text()==BASE and (r/'app/runtime').is_dir()
        mounted=any(subprocess.run(['mountpoint','-q',str(r/t)]).returncode==0 for t in ('dev','proc','sys','opt/nvidia-driver')) if r.is_dir() else False
        cache_status.append({'path':str(candidate),'exists':candidate.exists(),'complete':complete,'mounted':mounted})
        if complete and not mounted and base_dir is None:base_dir=candidate
    free=shutil.disk_usage(a.work).free
    (a.out/'cache.json').write_text(json.dumps({'candidates':cache_status,'free_gib':free/2**30,'chosen':str(base_dir) if base_dir else None},indent=2))
    if base_dir is None:
        if any(c['complete'] and c['mounted'] for c in cache_status):raise RuntimeError('Pinned cache is still mounted by a prior QA run. Stop that run or restart the Colab runtime; no cache was modified.')
        assert free>=28*2**30,f'Need 28 GiB free for fresh base; available {free/2**30:.2f} GiB. See cache.json. No old cache deleted.'
        base_dir=Path(tempfile.mkdtemp(prefix='base-qa3-',dir=a.work));root=base_dir/'bundle/rootfs';mark=base_dir/'unpacked.ok'
        stage('base_pull',base_dir=str(base_dir))
        run(['skopeo','copy','--override-os','linux','--override-arch','amd64','docker://'+BASE,'oci:'+str(base_dir/'oci')+':test'])
        stage('base_unpack',base_dir=str(base_dir))
        run(['umoci','unpack','--image',str(base_dir/'oci')+':test',base_dir/'bundle']);shutil.rmtree(base_dir/'oci');mark.write_text(BASE)
    else:
        root=base_dir/'bundle/rootfs';stage('cache_reused',base_dir=str(base_dir))
    stage('apply_overlay')
    # Match actual production manifest, not arbitrary source/benchmark files.
    manifest=json.loads((src/'overlay/production_manifest.json').read_text());ov=root/'app/overlay'
    for rel,h in manifest.items():
        f=src/'overlay'/rel;assert sha(f)==h;dest=ov/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
    shutil.copy2(src/'overlay/production_manifest.json',ov/'production_manifest.json')
    for n in ('app.js','index.html'):shutil.copy2(src/'image_app/web'/n,root/'app/image_app/web'/n)
    shutil.copy2(src/'image_app/service.py',root/'app/image_app/service.py')
    for p in ov.rglob('__pycache__'):shutil.rmtree(p)
    tmp=root/'tmp/dev211';tmp.mkdir(parents=True,exist_ok=True)
    for n in ('requirements-runtime.txt','requirements-qa.txt','check_dependencies.py','snapshot_constraints.py'):shutil.copy2(src/'deploy_v226'/n,tmp/n)
    dns=root/'etc/resolv.conf'
    if dns.is_symlink():dns.unlink()
    dns.write_bytes(Path('/etc/resolv.conf').read_bytes())
    # Tests copied for CPU gates only, never supplied to the HTTP model.
    qa=root/'qa';shutil.copytree(src/'tests',qa,dirs_exist_ok=True,ignore=shutil.ignore_patterns('reviewed_evidence_*.zip','__pycache__'))
    old=[json.loads(x) for x in (src/'deploy_v226/regression22.jsonl').read_text().splitlines() if x.strip()];new=json.loads((src/'tests/v226_dev2_text_cases.json').read_text());cases=new+old
    assert len(new)==12 and len(old)==22 and len({c['id'] for c in cases})==34
    cases+=json.loads((src/'tests/v226_dev214_cases.json').read_text());assert len(cases)==52 and len({c['id'] for c in cases})==52
    sys.path.insert(0,str(src/'deploy_v226'));from smoke import canonical
    (a.out/'protocol.json').write_text(json.dumps({'source_sha256':sha(a.source),'base':BASE,'cases_sha256':hashlib.sha256(json.dumps(cases,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'gpu':gpu,'modes':['owc','binary','funnel','hybrid'],'scope':'development replay, not independent holdout'},indent=2))
    stage('dependency_and_cpu_gate')
    with mounts(root):
        cmd=env(root,'control')
        for suffix,req in [('runtime','requirements-runtime.txt'),('qa','requirements-qa.txt')]:
            stage('install_'+suffix)
            base='/tmp/dev211/'+suffix+'.json';constraints='/tmp/dev211/'+suffix+'.txt'
            run(cmd+['python','/tmp/dev211/check_dependencies.py','snapshot',base]);run(cmd+['python','/tmp/dev211/snapshot_constraints.py',base,constraints]);run(cmd+['python','-m','pip','install','--no-cache-dir','-c',constraints,'-r','/tmp/dev211/'+req]);run(cmd+['python','/tmp/dev211/check_dependencies.py','verify',base])
        stage('native_preflight')
        run(cmd+['python','-m','pip','check']);run(cmd+['python','-c','from release_v215 import check_overlay; print("MANIFEST",len(check_overlay())); import torch; assert torch.cuda.is_available()'])
        cpu=cmd+['CUDA_VISIBLE_DEVICES='];run(cpu+['python','/app/runtime/verify_assets.py'])
        for n in ['test_v226_text.py','test_v226_text_semantic.py','test_v226_text_hotfix.py','test_v226_text_latency.py','test_v226_guarded.py','test_v226_properties.py','test_v226_text_proof.py','release_native_guard.py','release_native_text_proof.py','test_v226_choice_funnel.py','release_native_choice.py']:
            stage('cpu_test',test=n)
            r=subprocess.run(cpu+['python','/qa/'+n],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(a.out/(n+'.log')).write_text(r.stdout);print(r.stdout[-1200:]);assert r.returncode==0 and not re.search(r'\bskipped\b',r.stdout,re.I),n
        run([sys.executable,src/'tests/check_release_native.py',a.out/'release_native_guard.py.log'])
        stage('gpu_replay')
        log=a.out/'compare.log';rows=[]
        with log.open('wb') as f:p=subprocess.Popen(env(root,'compare')+['/bin/sh','-c',f'cd /app/runtime && exec python -m uvicorn service:app --host 127.0.0.1 --port {a.port} --workers 1 --no-access-log'],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            end=time.monotonic()+900
            while True:
                if p.poll() is not None:raise RuntimeError('Server exited: '+str(log))
                try:
                    h=request(a.port,'/health/ready',timeout=5)
                    if h['ready'] and h['budget']['checkpoint_budget_pass']:break
                except (OSError,ValueError,KeyError):pass
                if time.monotonic()>end:raise RuntimeError('Ready timeout')
                time.sleep(3)
            info=log.read_text(errors='replace');assert 'V226_READY ' in info and 'V226_TEXT_HOOK True' in info and 'V226_TEXT_READY ' in info
            (a.out/'compare_health.json').write_text(json.dumps(h,indent=2))
            stage('gpu_inference',mode='compare')
            with (a.out/'compare.jsonl').open('w') as f:
                for c in cases:
                    t=time.perf_counter();r=request(a.port,'/api/text',{'raw':c['raw']},timeout=180);elapsed=time.perf_counter()-t
                    v=canonical(r.get('canonical_answer'),c['kind']);gold=canonical(c['answer'],c['kind']);valid=r.get('valid') is True and v is not None and canonical(r.get('answer'),c['kind'])==v
                    report=r.get('choice_report') or {}; methods=report.get('methods',{});pred={}
                    for m in ('binary','funnel','hybrid'):
                        candidate=methods.get(m,{})
                        val=canonical(candidate.get('canonical'),c['kind']) if candidate.get('native_valid') else None
                        pred[m]={'activated':val is not None,'prediction':val if val is not None else v,'candidate':val,'fallback':val is None,'correct':(val is not None or valid) and (val if val is not None else v)==gold}
                    assert not report.get('applied'),'Compare mutated the live result'
                    if report.get('baseline') is not None:assert canonical(report['baseline'],c['kind'])==v,'Baseline mismatch'
                    row={'id':c['id'],'group':c.get('group','regression'),'kind':c['kind'],'expected':gold,'prediction':v,'valid':valid,'correct':valid and v==gold,'http_seconds':elapsed,'response':r,'alternatives':pred}
                    rows.append(row);f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());print(c['id'],v,{m:d['prediction'] for m,d in pred.items()},'gold',gold,'calls',report.get('calls'),round(elapsed,3),flush=True)
        finally:stop(p)
    def scores(subset,mode):
        def p(r):return r['prediction'] if mode=='owc' else r['alternatives'][mode]['prediction']
        def correct(r):return r['correct'] if mode=='owc' else r['alternatives'][mode]['correct']
        ma=[r for r in subset if r['kind']=='multi_answer'];tp=fp=fn=count_ok=0
        for r in ma:
            y=set(r['expected']);x=set(p(r) or '');tp+=len(x&y);fp+=len(x-y);fn+=len(y-x);count_ok+=len(x)==len(y)
        return {'n':len(subset),'correct':sum(correct(r) for r in subset),'ma_n':len(ma),'ma_correct':sum(correct(r) for r in ma),'micro_precision':tp/(tp+fp) if tp+fp else None,'micro_recall':tp/(tp+fn) if tp+fn else None,'count_accuracy':count_ok/len(ma) if ma else None,'activation_count':0 if mode=='owc' else sum(r['alternatives'][mode]['activated'] for r in subset),'rescues':[r['id'] for r in subset if not r['correct'] and correct(r)],'regressions':[r['id'] for r in subset if r['correct'] and not correct(r)]}
    modes=('owc','binary','funnel','hybrid')
    groups={'text12':rows[:12],'regression22':rows[12:34],'source8':[r for r in rows if r['id'].startswith('cf-source-')],'permutation8':[r for r in rows if r['id'].startswith('cf-perm-')],'target3':[r for r in rows if r['id']=='dev2-text-12' or r['id'].startswith('cf-repeat-')]}
    guard_ids={'frame','frame-prose','end-to-end','bit','prop','nyquist','shannon','scope'}
    guard_count=sum(str(r['response'].get('solver_rule')).startswith('v226_guard_') for r in rows if r['id'] in guard_ids)
    evaluated=[r for r in rows if (r['response'].get('choice_report') or {}).get('methods')]
    calls=[(r['response'].get('choice_report') or {}).get('calls') for r in evaluated];calls=[v for v in calls if isinstance(v,int)]
    report={'scope':'developer replay and new source-led cases; not holdout; alternatives are native-validated shadow candidates with OWC fallback','n':len(rows),'groups':{g:{m:scores(rs,m) for m in modes} for g,rs in groups.items()},'guard_activations':guard_count,'scored_requests':len(evaluated),'scoring_calls_total':sum(calls),'scoring_calls_p50':statistics.median(calls) if calls else None,'extra_latency_p50_s':statistics.median((r['response']['choice_report'].get('latency_s') or 0) for r in evaluated) if evaluated else None,'method_status':{m:{'candidate_count':sum(r['alternatives'][m]['activated'] for r in rows),'abstain_count':sum(not r['alternatives'][m]['activated'] for r in evaluated)} for m in modes[1:]}}
    report['candidate_gates']={}
    for m in modes[1:]:
        g=report['groups'];report['candidate_gates'][m]={'dev_replay_pass':g['text12'][m]['correct']==12 and g['regression22'][m]['correct']==22 and guard_count==8 and g['target3'][m]['correct']==3 and not any(g[k][m]['regressions'] for k in ('text12','regression22','source8','permutation8')) and g['target3'][m]['activation_count']==3,'source8_delta':g['source8'][m]['correct']-g['source8']['owc']['correct'],'permutation8_delta':g['permutation8'][m]['correct']-g['permutation8']['owc']['correct'],'production_authorized':False}
    stage('completed')
    (a.out/'summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps(report,indent=2,ensure_ascii=False));return 0 if evaluated and any(r['alternatives'][m]['activated'] for r in rows for m in modes[1:]) else 2
if __name__=='__main__':
    try:sys.exit(main())
    except BaseException as exc:
        if isinstance(exc,SystemExit):raise
        traceback.print_exc()
        try:
            out=Path(sys.argv[sys.argv.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
            last=json.loads((out/'stage.json').read_text()) if (out/'stage.json').exists() else None
            (out/'failure.json').write_text(json.dumps({'last_stage':last,'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()},ensure_ascii=False,indent=2))
        except Exception:traceback.print_exc()
        sys.exit(1)
