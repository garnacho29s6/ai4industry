"""CPU replay or optional fresh GPU proof-retrieval QA; same successful ABI preflight."""
import argparse,os,sys,subprocess,tempfile,traceback,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent

def run(a):
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    paths=('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tests/dev297','tests/dev298','tools');env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/x) for x in paths),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='2',PYTHONUNBUFFERED='1');env.pop('PYTHONHOME',None)
    for x in paths:sys.path.insert(0,str(ROOT/x))
    from abi293 import isolated_dependencies
    from run296 import run_log
    def task(script,args,name,python=sys.executable,local_env=None):
        print('STAGE',name,flush=True);run_log([python,script,*args],local_env or env,out/(name+'.log'))
    task(ROOT/'tools/verify_source.py',[],'source')
    with tempfile.TemporaryDirectory(prefix='dev298-') as td:
        td=Path(td);py=sys.executable
        if a.gpu:
            if a.base is None or a.cache is None:raise ValueError('GPU mode requires base audit and cache')
            import fcntl
            lock=open('/content/ai4i-qa3.lock' if Path('/content').is_dir() else '/tmp/ai4i-qa3.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            print('STAGE isolated_dependencies',flush=True);py,target=isolated_dependencies(ROOT,td,out);env['PYTHONPATH']+=os.pathsep+str(target)
            task(ROOT/'tests/dev296/gpu_smoke.py',[out/'host_active_imports.json'],'runtime_import_check',py)
        cpuenv=dict(env,CUDA_VISIBLE_DEVICES='')
        for script,name in [(HERE/'test_dev298.py','contracts'),(ROOT/'tests/dev297/test_dev297.py','prior_contracts')]:task(script,[],name,py,cpuenv)
        task(HERE/'replay298.py',['--prior',a.prior,'--out',out/'replay'],'replay',py,cpuenv)
        if not a.gpu:return 0
        task(HERE/'score298.py',['--mode','prepare','--report',a.prior,'--base',a.base,'--out',td],'prepare',py,cpuenv)
        from prepare_dev29 import prepare
        for key in ('e5','bge'):
            queries=td/'queries.json';args=['--key',key,'--catalogue',td/'catalogue.json','--queries',queries,'--budget',td/'budget.json','--out',out/key,'--model',td/'model']
            if key=='e5':args+=['--vectors',td/'vectors.npy']
            else:
                rr=json.loads((out/'e5/ranks.json').read_text());pools={i:r['navigation']['rrf_graph'] for i,r in rr.items() if r['navigation']['bge_requested']};qs=[q for q in json.loads(queries.read_text()) if q['id'] in pools];(td/'bge_queries.json').write_text(json.dumps(qs,ensure_ascii=False));(td/'pools.json').write_text(json.dumps(pools));args[args.index('--queries')+1]=td/'bge_queries.json';args+=['--pools',td/'pools.json']
                if not qs:(out/'bge').mkdir();(out/'bge/ranks.json').write_text('{}');continue
            snapshot=prepare(a.cache,key);shutil.copytree(snapshot,td/'model')
            try:task(HERE/'neural298.py',args,key,py)
            finally:shutil.rmtree(td/'model')
        task(HERE/'score298.py',['--mode','score','--report',a.prior,'--out',out],'fresh_score',py,cpuenv)
    return 0
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--gpu',action='store_true');p.add_argument('--base',type=Path);p.add_argument('--cache',type=Path);a=p.parse_args()
    try:raise SystemExit(run(a))
    except Exception:
        a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());traceback.print_exc();raise SystemExit(1)
