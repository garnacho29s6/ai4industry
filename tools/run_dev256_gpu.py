"""DEV2.5–2.6 planner and NLI shadow experiment — fast QA on pinned base; never publishes images.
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
    return ['chroot',str(root),'/usr/bin/env','LD_LIBRARY_PATH=/opt/nvidia-driver','CC=/usr/bin/gcc','TRITON_LIBCUDA_PATH=/opt/nvidia-driver','PYTHONPATH=/app/runtime:/app/overlay:/app/image_app','AI4I_ADAPTER=/app/epoch_2','HF_HUB_OFFLINE=1','TRANSFORMERS_OFFLINE=1','HF_DATASETS_OFFLINE=1','HF_HUB_DISABLE_TELEMETRY=1','TOKENIZERS_PARALLELISM=false','OMP_THREAD_LIMIT=2','PYTHONUNBUFFERED=1','AI4I_FULLBOOK_MODE=shadow','AI4I_V226_MODE=guard','AI4I_V226_PLANNER=off','AI4I_V226_COMPACT='+('shadow' if mode=='guard' else 'off'),'AI4I_V226_NLI='+('shadow' if mode=='guard' else 'off'),'AI4I_V226_NLI_PATH=/app/experimental_models/mdeberta','AI4I_V226_TEXT_MODE='+('assist' if mode in ('advisory','guard') else 'off'),'AI4I_V226_TEXT_RANK=contrastive','AI4I_V226_TEXT_PROOF='+({'advisory':'advisory','guard':'guard'}.get(mode,'off')),'AI4I_V226_CHOICE=off','AI4I_V226_CLAIM_MODE='+('guard' if mode=='guard' else 'off')]
def stop(p):
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGTERM)
        try:p.wait(30)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--work',type=Path,default=Path('/content/ai4i-dev211'));ap.add_argument('--out',type=Path,required=True);ap.add_argument('--reuse-dev21',action='store_true');ap.add_argument('--port',type=int,default=19011);ap.add_argument('--expected-source',required=True);a=ap.parse_args()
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
    assert sha(a.source)==a.expected_source,'Expected verified DEV2.2–2.4 source ZIP'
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
    stage('prepare_nli_snapshot')
    try:
        sys.path.insert(0,str(src/'tools'));from prepare_nli_snapshot import prepare
        snapshot=prepare(a.source.parent.parent/'model_cache')
        shutil.copytree(snapshot,root/'app/experimental_models/mdeberta',dirs_exist_ok=True)
        (a.out/'nli_snapshot.json').write_text((snapshot/'snapshot_manifest.json').read_text())
    except Exception as exc:
        (a.out/'nli_setup_error.txt').write_text(traceback.format_exc());print('NLI setup unavailable:',repr(exc),flush=True)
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
    old=[json.loads(x) for x in (src/'deploy_v226/regression22.jsonl').read_text().splitlines() if x.strip()];new=json.loads((src/'tests/v226_dev2_text_cases.json').read_text());extra=json.loads((src/'tests/v226_claim_cases.json').read_text());diagnostic=json.loads((src/'tests/v226_dev256_cases.json').read_text());cases=new+old+extra+diagnostic
    assert len(new)==12 and len(old)==22 and len(extra)==8 and len(diagnostic)==12 and len({c['id'] for c in cases})==54
    sys.path.insert(0,str(src/'deploy_v226'));from smoke import canonical
    (a.out/'protocol.json').write_text(json.dumps({'source_sha256':sha(a.source),'base':BASE,'cases_sha256':hashlib.sha256(json.dumps(cases,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'gpu':gpu,'modes':['guard'],'choice':'off','text_assist':'on','comparison':'DEV2.1.3 Fast Guard 34/34, historical only','claim_mode':'guard','scope':'development replay, not independent holdout'},indent=2))
    stage('dependency_and_cpu_gate')
    with mounts(root):
        cmd=env(root,'control')
        for suffix,req in [('runtime','requirements-runtime.txt'),('qa','requirements-qa.txt')]:
            stage('install_'+suffix)
            base='/tmp/dev211/'+suffix+'.json';constraints='/tmp/dev211/'+suffix+'.txt'
            run(cmd+['python','/tmp/dev211/check_dependencies.py','snapshot',base]);run(cmd+['python','/tmp/dev211/snapshot_constraints.py',base,constraints]);run(cmd+['python','-m','pip','install','--no-cache-dir','-c',constraints,'-r','/tmp/dev211/'+req]);run(cmd+['python','/tmp/dev211/check_dependencies.py','verify',base])
        stage('native_preflight')
        run(cmd+['python','-m','pip','check']);run(cmd+['python','-c','from release_v215 import check_overlay; print("MANIFEST",len(check_overlay())); import torch; assert torch.cuda.is_available()'])
        cpu=cmd+['CUDA_VISIBLE_DEVICES=','AI4I_V226_COMPACT=off','AI4I_V226_NLI=off'];run(cpu+['python','/app/runtime/verify_assets.py'])
        for n in ['test_v226_text.py','test_v226_text_semantic.py','test_v226_text_hotfix.py','test_v226_text_latency.py','test_v226_guarded.py','test_v226_properties.py','test_v226_text_proof.py','release_native_guard.py','release_native_text_proof.py','test_v226_claims.py','release_native_claims.py','test_v226_dev256.py']:
            stage('cpu_test',test=n)
            r=subprocess.run(cpu+['python','/qa/'+n],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(a.out/(n+'.log')).write_text(r.stdout);print(r.stdout[-1200:]);assert r.returncode==0 and not re.search(r'\bskipped\b',r.stdout,re.I),n
        run([sys.executable,src/'tests/check_release_native.py',a.out/'release_native_guard.py.log'])
        stage('gpu_replay')
        results={}
        for mode in ('guard',):
            stage('gpu_mode',mode=mode)
            log=a.out/(mode+'.log');rows=[]
            with log.open('wb') as f:p=subprocess.Popen(env(root,mode)+['/bin/sh','-c',f'cd /app/runtime && exec python -m uvicorn service:app --host 127.0.0.1 --port {a.port} --workers 1 --no-access-log'],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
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
                info=log.read_text(errors='replace');assert 'V226_READY ' in info
                if mode in ('advisory','guard'):assert 'V226_TEXT_HOOK True' in info and 'V226_TEXT_READY ' in info
                (a.out/(mode+'_health.json')).write_text(json.dumps(h,indent=2))
                stage('gpu_inference',mode=mode)
                with (a.out/(mode+'.jsonl')).open('w') as f:
                    for c in sorted(cases,key=lambda c:0 if c['id']=='dev2-text-12' else 1 if c['id'].startswith('dev24-table-') else 2):
                        offset=log.stat().st_size;t=time.perf_counter();r=request(a.port,'/api/text',{'raw':c['raw']},timeout=180);elapsed=time.perf_counter()-t
                        v=canonical(r.get('canonical_answer'),c['kind']);gold=canonical(c['answer'],c['kind']);valid=r.get('valid') is True and v is not None and canonical(r.get('answer'),c['kind'])==v
                        with log.open('rb') as lf:lf.seek(offset);lines=lf.read().decode('utf8',errors='replace').splitlines()
                        trace=[{'marker':x.split(' ',1)[0],**json.loads(x.split(' ',1)[1])} for x in lines if x.startswith(('V226_TEXT_ASSIST ','V226_TEXT_PROOF_ADVISORY ','V226_TEXT_PROOF_GUARD ','V226_CLAIM_GUARD ','V226_NLI ','V226_COMPACT '))]
                        row={'id':c['id'],'expected':gold,'prediction':v,'valid':valid,'correct':valid and v==gold,'http_seconds':elapsed,'response':r,'traces':trace};rows.append(row);f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();print(mode,c['id'],v,row['correct'],round(elapsed,3),flush=True)
                        if c['id']=='dev2-text-12':
                            assert row['correct'] and r.get('solver_rule')=='v226_text_proof_parity' and any(t.get('marker')=='V226_TEXT_PROOF_GUARD' and t.get('source_block')=='b00441' for t in trace), 'Target proof not reached or incorrect; see guard.jsonl'
                if mode == 'guard':
                    target_case=next(c for c in new if c['id']=='dev2-text-12')
                    repeats=[]
                    for repeat in range(1):
                        offset=log.stat().st_size;t=time.perf_counter()
                        resp=request(a.port,'/api/text',{'raw':target_case['raw']},timeout=180)
                        elapsed=time.perf_counter()-t
                        with log.open('rb') as lf:
                            lf.seek(offset);lines=lf.read().decode('utf8',errors='replace').splitlines()
                        traces=[{'marker':x.split(' ',1)[0],**json.loads(x.split(' ',1)[1])} for x in lines if x.startswith(('V226_TEXT_ASSIST ','V226_TEXT_PROOF_ADVISORY ','V226_TEXT_PROOF_GUARD ','V226_CLAIM_GUARD ','V226_NLI ','V226_COMPACT '))]
                        pred=canonical(resp.get('canonical_answer'),target_case['kind']);gold=canonical(target_case['answer'],target_case['kind'])
                        valid=resp.get('valid') is True and pred is not None and canonical(resp.get('answer'),target_case['kind'])==pred
                        repeats.append({'repeat':repeat+1,'prediction':pred,'valid':valid,'correct':valid and pred==gold,'http_seconds':elapsed,'traces':traces,'source_injected':any('b00441' in t.get('packet_source_blocks',[]) for t in traces),'proof_guard':resp.get('solver_rule')=='v226_text_proof_parity' and any(t.get('marker')=='V226_TEXT_PROOF_GUARD' and t.get('source_block')=='b00441' for t in traces),'proof_advisory':any(t.get('marker')=='V226_TEXT_PROOF_ADVISORY' for t in traces)})
                        (a.out/(mode+'_target_repeats.json')).write_text(json.dumps(repeats,ensure_ascii=False,indent=2))
                        print('target replay',repeat+1,pred,repeats[-1]['source_injected'],flush=True)
                results[mode]=rows
            finally:stop(p)
    rows=results['guard']; by={r['id']:r for r in rows}
    guard_ids={'frame','frame-prose','end-to-end','bit','prop','nyquist','shannon','scope'}
    target=by['dev2-text-12']; repeats=json.loads((a.out/'guard_target_repeats.json').read_text())
    proof_ids=[r['id'] for r in rows if r['response'].get('solver_rule')=='v226_text_proof_parity']
    report={'text_correct':sum(by[c['id']]['correct'] for c in new),'regression_correct':sum(by[c['id']]['correct'] for c in old),'guard_activations':sum(by[i]['correct'] and str(by[i]['response'].get('solver_rule')).startswith('v226_guard_') for i in guard_ids),'target_prediction':target['prediction'],'target_rule':target['response'].get('solver_rule'),'proof_activations':proof_ids,'target_repeats':repeats,'text_p50_s':statistics.median(by[c['id']]['http_seconds'] for c in new),'scope':'34 known development cases, one repeat, one server; previous baseline historical only; no release promotion'}
    claim_ids=[r['id'] for r in rows if r['response'].get('solver_rule')=='v226_claim_table']
    extra_ids={c['id'] for c in extra}
    report.update(claim_correct=sum(by[c['id']]['correct'] for c in extra),claim_activations=claim_ids,claim_unexpected=[i for i in claim_ids if i not in extra_ids],scope='42 developer cases; 8 source-led table fixtures; historical baseline only; no holdout')
    report['gate_pass']=report['claim_correct']==8 and bool(claim_ids) and not report['claim_unexpected'] and report['text_correct']==12 and report['regression_correct']==22 and report['guard_activations']==8 and proof_ids==['dev2-text-12'] and len(repeats)==1 and all(x['correct'] and x['proof_guard'] for x in repeats)
    # Counterfactual evaluation only; native answers remain the reference. No gold to inference.
    experiments={}
    for field in ('compact_report','neural_report'):
        attempted=[(r,r['response'][field]) for r in rows if isinstance(r['response'].get(field),dict)]
        candidates=[]
        for r,d in attempted:
            c=next(x for x in cases if x['id']==r['id']);pred=canonical(d.get('candidate'),c['kind'])
            if pred is not None:candidates.append((r,pred))
        changed=[(r,pred) for r,pred in candidates if pred!=r['prediction']]
        experiments[field]={'attempted':len(attempted),'scored_or_candidate':sum(d.get('status') in ('scored','candidate') for _,d in attempted),'candidate_count':len(candidates),'candidate_correct':sum(p==r['expected'] for r,p in candidates),'rescues':[r['id'] for r,p in changed if p==r['expected'] and not r['correct']],'regressions':[r['id'] for r,p in changed if p!=r['expected'] and r['correct']],'counterfactual_correct':sum(r['correct'] for r in rows)+sum(p==r['expected'] and not r['correct'] for r,p in changed)-sum(p!=r['expected'] and r['correct'] for r,p in changed),'median_extra_ms':statistics.median([d['latency_ms'] for _,d in attempted if 'latency_ms' in d]) if any('latency_ms' in d for _,d in attempted) else None,'attempt_details':[{'id':r['id'],'status':d.get('status'),'candidate':d.get('candidate'),'reason':d.get('reason')} for r,d in attempted]}
    report['experiments']=experiments
    report['diagnostic_correct']=sum(by[c['id']]['correct'] for c in diagnostic)
    report['baseline_correct_total']=sum(r['correct'] for r in rows)
    report['nli_budget']=h['budget'].get('experimental_nli');report['nli_error']=h['budget'].get('experimental_nli_error')
    report['experiment_complete']=bool(report['nli_budget']) and experiments['neural_report']['scored_or_candidate']>0 and experiments['compact_report']['attempted']>0
    report['scope']='42 prior development cases plus 8 previous Choice diagnostics and 4 new numerical developer diagnostics; shadow counterfactuals, no independent holdout or promotion'
    stage('completed')
    (a.out/'summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps(report,indent=2,ensure_ascii=False));return 0 if report['gate_pass'] and report['experiment_complete'] else 2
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

