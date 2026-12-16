"""DEV3.4 isolated guarded trial QA. One pinned FTReady server. No production promotion."""
import argparse,hashlib,json,os,sys,subprocess,shutil,zipfile,tempfile,fcntl,socket,time,statistics,traceback,platform,signal
from pathlib import Path

def dump(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2,default=str))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()
def stage(out,name,**kw):
    r={'stage':name,'time':time.strftime('%Y-%m-%dT%H:%M:%S%z'),**kw};dump(out/'stage.json',r)
    with (out/'stages.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
    print('STAGE',json.dumps(r),flush=True)
def task(cmd,log,env=None,cwd=None):
    with log.open('w') as f:
        p=subprocess.Popen(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env,cwd=cwd)
        try:
            for line in p.stdout:print(line,end='',flush=True);f.write(line);f.flush()
            if p.wait()!=0:raise RuntimeError('Stage failed: '+str(log))
        finally:
            if p.poll() is None:p.terminate();p.wait()
def p50(xs):return statistics.median(xs) if xs else None

def display_canonical(value,kind,opts,canonical):
    # The public API uses Đ/S for true/false display, while canonical_answer
    # is a bool. Accept these only for the explicit A. Đúng / B. Sai contract.
    if kind=='true_false' and isinstance(value,str):
        normalized={k:v.strip().casefold() for k,v in opts.items()} if isinstance(opts,dict) and all(isinstance(v,str) for v in opts.values()) else {}
        if normalized=={'A':'đúng','B':'sai'}:
            short={'đ':'A','s':'B'}.get(value.strip().casefold())
            if short is not None:return short
    return canonical(value,kind,opts)

def compare(c,r,baseline,canonical,gold):
    g=gold(c);pred=r.get('candidate');ok=pred==g and (pred is None or set(c.get('records',[]))<=set(r.get('proof_ids',[])))
    row={'id':c['id'],'suite':c.get('suite','legacy54'),'expected':g,'candidate':pred,'proof_correct':ok,'wrong_candidate':pred is not None and not ok,'shadow':r}
    if baseline is not None:
        from sample_parser import split_sample
        (_,kind),_,opts=split_sample(c['raw']);v=canonical(baseline.get('canonical_answer'),kind,opts);valid=baseline.get('valid') is True and v is not None and display_canonical(baseline.get('answer'),kind,opts,canonical)==v
        row.update(baseline_prediction=v,baseline_valid=valid,baseline_correct=valid and v==g,counterfactual_correct=(pred==g) if pred is not None else valid and v==g,rescue=pred is not None and pred==g and not(valid and v==g),regression=pred is not None and pred!=g and valid and v==g,response=baseline)
    return row

def main(a):
    out=a.out;out.mkdir(parents=True,exist_ok=True);stage(out,'preflight')
    assert platform.machine()=='x86_64' and os.geteuid()==0 and (Path('/usr/lib64-nvidia')/'libcuda.so.1').exists(),'Colab x86_64 GPU runtime required'
    if sha(a.source)!=a.expected_source:raise ValueError('source SHA256 mismatch')
    a.work.mkdir(parents=True,exist_ok=True)
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version,memory.total','--format=csv,noheader'],text=True);(out/'gpu.txt').write_text(gpu)
    lock=open('/content/ai4i-qa3.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with tempfile.TemporaryDirectory(prefix='dev30-src-',dir=a.work) as td:
        src=Path(td)
        with zipfile.ZipFile(a.source) as z:
            for i in z.infolist():
                if not (src/i.filename).resolve().is_relative_to(src):raise ValueError('unsafe ZIP path')
            z.extractall(src)
        stage(out,'verify_source');task([sys.executable,src/'tools/verify_source.py'],out/'source.log',cwd=src)
        sys.path.insert(0,str(src/'tools'));sys.path.insert(0,str(src/'tests/dev30'))
        from run_dev28_gpu import BASE,mounts,run,request,env,stop
        from cases30 import build,gold,canonical,PATHS
        from dev30_shadow.integration import raw_id
        from sample_parser import split_sample
        stage(out,'r2p_host_contract');task([sys.executable,src/'tests/dev31/test_dev31.py'],out/'r2p_contract.log',cwd=src)
        stage(out,'prop32_host_contract');task([sys.executable,src/'tests/dev32/test_dev32.py'],out/'prop32_contract.log',cwd=src)
        stage(out,'gate_host_contract');task([sys.executable,src/'tests/dev34/test_dev34.py'],out/'gate_contract.log',cwd=src)
        stage(out,'gold_host_contract');task([sys.executable,src/'tests/dev34/test_gold341.py'],out/'gold_contract.log',cwd=src)
        sys.path.insert(0,str(src/'tests/dev34'));sys.path.insert(0,str(src/'tests/dev31'))
        from cases34 import build_dev,BAD
        stage(out,'prepare_cases');cases,probes,full=build();development=build_dev()
        # Invalid answer keys must fail before any GPU calls; None allowed only for abstention probes.
        for c in probes:gold(c)
        for c in cases+full+development:
            if gold(c) is None:raise ValueError('Missing HTTP gold: '+c['id'])
        dump(out/'protocol.json',{'source_sha256':a.expected_source,'base':BASE,'legacy_cases':54,'new_full_http':len(full),'proof_only':len(probes),'fresh_holdout_used':False,'mode':'isolated guarded trial; actual runtime binding; no gold in HTTP; no production promotion','development_cases':len(development),'adversarial_cases':len(BAD),'gpu':gpu,'case_digest':hashlib.sha256(json.dumps(cases+probes,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'development_digest':hashlib.sha256(json.dumps(development+BAD,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'encoders':'off; no new checkpoint loaded'})
        # Same pinned Docker base as successful DEV2.8.2; reuse existing unmounted cache or restore if lost.
        stage(out,'cache_check');candidates=[a.work/'base',Path('/content/ai4i-guard14/base')]+sorted(a.work.glob('base-qa3-*'));cs=[];base_dir=None
        for d in candidates:
            r=d/'bundle/rootfs';m=d/'unpacked.ok';complete=m.is_file() and m.read_text()==BASE and (r/'app/runtime').is_dir();mounted=any(subprocess.run(['mountpoint','-q',str(r/t)]).returncode==0 for t in ('dev','proc','sys','opt/nvidia-driver')) if r.is_dir() else False;cs.append({'path':str(d),'complete':complete,'mounted':mounted})
            if complete and not mounted and base_dir is None:base_dir=d
        free=shutil.disk_usage(a.work).free;dump(out/'cache.json',{'candidates':cs,'chosen':str(base_dir) if base_dir else None,'free_gib':free/2**30})
        if any(x['complete'] and x['mounted'] for x in cs):raise RuntimeError('Pinned cache mounted by another process; stop previous QA. No cache modified.')
        if not all(shutil.which(x) for x in ('skopeo','umoci','node')):
            stage(out,'host_tools');run(['apt-get','update','-qq']);run(['apt-get','install','-y','-qq','skopeo','umoci','nodejs'])
        if base_dir is None:
            if a.no_pull:raise RuntimeError('Pinned runtime absent and --no-pull set. No cache removed.')
            if free<28*2**30:raise RuntimeError('Need 28 GiB free to restore pinned runtime. No cache removed.')
            base_dir=Path(tempfile.mkdtemp(prefix='base-qa3-',dir=a.work));stage(out,'base_pull',base_dir=str(base_dir));run(['skopeo','copy','--override-os','linux','--override-arch','amd64','docker://'+BASE,'oci:'+str(base_dir/'oci')+':test']);stage(out,'base_unpack');run(['umoci','unpack','--image',str(base_dir/'oci')+':test',base_dir/'bundle']);shutil.rmtree(base_dir/'oci');(base_dir/'unpacked.ok').write_text(BASE)
        else:stage(out,'cache_reused',base_dir=str(base_dir))
        root=base_dir/'bundle/rootfs';ov=root/'app/overlay';stage(out,'apply_overlay')
        m=json.loads((src/'overlay/production_manifest.json').read_text())
        for rel,h in m.items():
            f=src/'overlay'/rel
            if sha(f)!=h:raise ValueError('production hash '+rel)
            d=ov/rel;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,d)
        shutil.copy2(src/'overlay/production_manifest.json',ov/'production_manifest.json')
        # Replace only dedicated DEV3.0 directory; never remove existing baseline caches.
        sh=ov/'dev30_shadow'
        if sh.exists():shutil.rmtree(sh)
        shutil.copytree(src/'overlay/dev30_shadow',sh,ignore=shutil.ignore_patterns('__pycache__'))
        for n in ('service.py','dev30_service.py','dev34_service.py'):shutil.copy2(src/'image_app'/n,root/'app/image_app'/n)
        for n in ('app.js','index.html'):shutil.copy2(src/'image_app/web'/n,root/'app/image_app/web'/n)
        for p in ov.rglob('__pycache__'):shutil.rmtree(p)
        tmp=root/'tmp/dev211';tmp.mkdir(parents=True,exist_ok=True)
        for n in ('requirements-runtime.txt','requirements-qa.txt','check_dependencies.py','snapshot_constraints.py'):shutil.copy2(src/'deploy_v226'/n,tmp/n)
        dns=root/'etc/resolv.conf'
        if dns.is_symlink():dns.unlink()
        dns.write_bytes(Path('/etc/resolv.conf').read_bytes())
        # Preserve prior answer-producing flags, disable only prior advisory neural readers/captures.
        cmd=[x for x in env(root,'guard') if not x.startswith(('AI4I_V228_SHADOW=','AI4I_V228_READER=','AI4I_V226_EXPERTS='))]+['AI4I_V228_SHADOW=off','AI4I_V228_READER=off','AI4I_V226_EXPERTS=off','AI4I_DEV30_SHADOW=on','AI4I_DEV30_QA=on','AI4I_DEV31_R2P=on','AI4I_DEV32_PROP=on','AI4I_DEV34_MODE=trial','AI4I_DEV34_QA=on']
        with mounts(root):
            stage(out,'dependency_preflight')
            # The exact same chroot dependency method succeeded in DEV2.8.2. Fast path if all runtime deps already import and satisfy requirements.
            chk=subprocess.run(cmd+['python','-c','import sympy,pint,z3,networkx,pydantic,rapidfuzz,numpy; import torch; assert torch.cuda.is_available()'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/'dependency_import.log').write_text(chk.stdout)
            if chk.returncode:
                for suffix,req in [('runtime','requirements-runtime.txt')]:
                    stage(out,'install_'+suffix);base='/tmp/dev211/'+suffix+'.json';constraints='/tmp/dev211/'+suffix+'.txt';run(cmd+['python','/tmp/dev211/check_dependencies.py','snapshot',base]);run(cmd+['python','/tmp/dev211/snapshot_constraints.py',base,constraints]);task(cmd+['python','-m','pip','install','--no-cache-dir','-c',constraints,'-r','/tmp/dev211/'+req],out/'install_runtime.log');run(cmd+['python','/tmp/dev211/check_dependencies.py','verify',base])
            task(cmd+['python','-m','pip','check'],out/'pip_check.log')
            task(cmd+['CUDA_VISIBLE_DEVICES=','python','/app/runtime/verify_assets.py'],out/'assets.log')
            stage(out,'real_binding_preflight')
            task(cmd+['CUDA_VISIBLE_DEVICES=','python','-c','import json; from dev30_service import verify_shadow; from ai4industry.runtime import ROOT; from release_v215 import check_runtime,check_overlay; from fullbook.bridge import runtime_binding,binding_summary; from dev30_shadow.integration import RuntimeShadow; check_runtime(ROOT,"/app/epoch_2"); check_overlay(); print("SHADOW_MANIFEST",verify_shadow()); b=runtime_binding(str(ROOT)); print("BINDING",json.dumps(binding_summary(b))); print("SHADOW_READY",json.dumps(RuntimeShadow(b).info))'],out/'real_binding.log')
            with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
            stage(out,'server_start',port=port);log=out/'server.log'
            with log.open('wb') as f:p=subprocess.Popen(cmd+['/bin/sh','-c',f'cd /app/runtime && exec python -m uvicorn dev34_service:app --host 127.0.0.1 --port {port} --workers 1 --no-access-log'],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                end=time.monotonic()+900
                while True:
                    if p.poll() is not None:raise RuntimeError('Server exited; see server.log')
                    try:
                        health=request(port,'/health/ready',timeout=5)
                        if health['ready'] and health['budget']['checkpoint_budget_pass']:break
                    except (OSError,ValueError,KeyError):pass
                    if time.monotonic()>end:raise RuntimeError('Server readiness timeout')
                    time.sleep(3)
                st=request(port,'/api/dev34/status');dump(out/'health.json',health);dump(out/'gate_status.json',st)
                if not st['ready'] or st['mode']!='trial' or st['circuit_open']:raise RuntimeError('DEV3.4 not ready: '+str(st.get('error')))
                stage(out,'proof_only',n=len(probes));proof_rows=[]
                with (out/'proofs.jsonl').open('w') as f:
                    for c in probes:
                        result=request(port,'/api/dev34/audit',{'raw':c['raw']});rep=result['proof'];assert rep['raw_sha256']==raw_id(c['raw']) and rep['automatic_answer_allowed'] is False and rep['model_calls']==0
                        row=compare(c,rep,None,canonical,gold);row['gate_candidate']=result['eligible'];row['gate_reason']=result['reason'];proof_rows.append(row);f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
                stage(out,'adversarial_audit',n=len(BAD));bad_rows=[]
                for i,q in enumerate(BAD):
                    result=request(port,'/api/dev34/audit',{'raw':q});bad_rows.append({'id':i,'gate_candidate':result['eligible'],'reason':result['reason']})
                dump(out/'adversarial.json',bad_rows)
                stage(out,'paired_http',n=len(cases)+len(full)+len(development));http=[]
                with (out/'http.jsonl').open('w') as f:
                    for c in cases+full+development:
                        offset=log.stat().st_size;t=time.perf_counter();resp=request(port,'/api/text',{'raw':c['raw']},timeout=180);elapsed=(time.perf_counter()-t)*1000
                        with log.open('rb') as ff:ff.seek(offset);lines=ff.read().decode(errors='replace').splitlines()
                        rr=[json.loads(x.split(' ',1)[1]) for x in lines if x.startswith('DEV34_GATE ')];assert len(rr)==1 and rr[0]['raw_sha256']==raw_id(c['raw']),'missing/mismatched gate trace';trace=rr[0]
                        # Accepted trial cases alone need a separate baseline call.
                        # For fallback the trial already ran the original solver exactly once.
                        if trace['served']:
                            assert resp['route']=='DEV34_TEXT' and trace['candidate'] is not None
                            t=time.perf_counter();base=request(port,'/api/dev34/baseline',{'raw':c['raw']},timeout=180);base_ms=(time.perf_counter()-t)*1000
                        else:
                            assert resp.get('route')!='DEV34_TEXT';base=resp;base_ms=None
                        (_,kind),_,opts=split_sample(c['raw']);g=gold(c)
                        def pred(r):
                            v=canonical(r.get('canonical_answer'),kind,opts)
                            return v if r.get('valid') is True and v is not None and display_canonical(r.get('answer'),kind,opts,canonical)==v else None
                        pv=pred(resp);bv=pred(base)
                        row={'id':c['id'],'suite':'legacy54' if c in cases else ('source_led24' if c in full else 'development16'),'expected':g,'trial_prediction':pv,'baseline_prediction':bv,'baseline_correct':bv==g,'trial_correct':pv==g,'rescue':pv==g and bv!=g,'regression':bv==g and pv!=g,'gate':trace,'http_ms':elapsed,'paired_baseline_ms':base_ms,'response':resp,'baseline_response':base};http.append(row);f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();print(c['id'],bv,pv,trace['served'],round(elapsed,2),flush=True)
                final_status=request(port,'/api/dev34/status');dump(out/'final_status.json',final_status)
                mem=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,memory.total','--format=csv,noheader,nounits'],text=True);(out/'gpu_resident_memory_mib.txt').write_text(mem)
            finally:stop(p)
        stage(out,'score')
        def stats(rr):
            served=[r for r in rr if r['gate']['served']]
            return {'n':len(rr),'baseline_correct':sum(r['baseline_correct'] for r in rr),'trial_correct':sum(r['trial_correct'] for r in rr),'served':len(served),'wrong_served':[r['id'] for r in served if not r['trial_correct']],'rescues':[r['id'] for r in rr if r['rescue']],'regressions':[r['id'] for r in rr if r['regression']],'accepted_trial_http_p50_ms':p50([r['http_ms'] for r in served]),'accepted_paired_baseline_http_p50_ms':p50([r['paired_baseline_ms'] for r in served]),'fallback_gate_p50_ms':p50([r['gate']['gate_ms'] for r in rr if not r['gate']['served']]),'fallback_n':len(rr)-len(served)}
        groups={k:stats([r for r in http if r['suite']==k]) for k in ('legacy54','source_led24','development16')}
        proof_wrong=[r['id'] for r in proof_rows if not r['proof_correct'] or (r['gate_candidate'] is not None and r['gate_candidate']!=r['expected'])]
        summary={'experiment_complete':True,'release_promotion':False,'scope':'isolated trial only; actual runtime; known regression and source-led development, not independent; no FreshHoldout','groups':groups,'proof_only':{'n':len(proof_rows),'wrong':proof_wrong,'eligible':sum(r['gate_candidate'] is not None for r in proof_rows)},'adversarial_wrong':[r['id'] for r in bad_rows if r['gate_candidate'] is not None],'binding':st['info'],'checkpoint_budget':health['budget'],'neural_resident':False,'circuit_open':final_status['circuit_open']}
        summary['gate_pass']=len(http)==94 and len(proof_rows)==362 and not proof_wrong and not summary['adversarial_wrong'] and not summary['circuit_open'] and groups['legacy54']['trial_correct']==54 and groups['legacy54']['served']>0 and groups['development16']['served']>0 and all(not x['wrong_served'] and not x['regressions'] for x in groups.values())
        dump(out/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True);stage(out,'completed',gate_pass=summary['gate_pass']);return 0 if summary['gate_pass'] else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--expected-source',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,default=Path('/content/ai4i-dev211'));p.add_argument('--no-pull',action='store_true');a=p.parse_args()
    try:raise SystemExit(main(a))
    except Exception:
        a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());traceback.print_exc();raise SystemExit(1)
