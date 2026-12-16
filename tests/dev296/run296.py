"""CPU and optional GPU experiment launcher, source ZIP unpacked by notebook.
No Docker, venv, or installation into host; same ABI helper as successful DEV2.9.3.
"""
import argparse,os,subprocess,sys,tempfile,traceback,shutil,time,json
from pathlib import Path
from abi293 import prior_data,isolated_dependencies,dump,sha
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent

def run_log(cmd,env,path):
    with path.open('w') as f:
        p=subprocess.Popen(list(map(str,cmd)),env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        try:
            for line in p.stdout:print(line,end='',flush=True);f.write(line);f.flush()
            if p.wait()!=0:raise RuntimeError('Worker failed: '+path.name)
        finally:
            if p.poll() is None:p.terminate();p.wait()

def main(a):
    out=a.out;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/x) for x in ('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tools')),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='2',PYTHONUNBUFFERED='1');env.pop('PYTHONHOME',None)
    def stage(s):print('STAGE',s,flush=True);(out/'stage.txt').write_text(s+'\n')
    stage('verify_source');run_log([sys.executable,ROOT/'tools/verify_source.py'],env,out/'source.log')
    with tempfile.TemporaryDirectory(prefix='dev296-') as td:
        td=Path(td);py=sys.executable
        if a.gpu:
            if a.prior is None or a.cache is None:raise ValueError('GPU mode requires --prior and --cache')
            import fcntl
            lock=open('/content/ai4i-qa3.lock' if Path('/content').is_dir() else '/tmp/ai4i-qa3.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            prior=prior_data(a.prior);dump(out/'prior_comparison.json',prior)
            stage('isolated_dependencies');py,target=isolated_dependencies(ROOT,td,out);env['PYTHONPATH']+=os.pathsep+str(target)
            stage('tiny_gpu_smoke');run_log([py,HERE/'gpu_smoke.py',out/'host_active_imports.json'],env,out/'runtime_import_check.log')
        stage('cpu_contracts');run_log([py,HERE/'test_dev296.py'],dict(env,CUDA_VISIBLE_DEVICES=''),out/'contracts.log')
        stage('cpu_audit_retrieval');cpu=out/'cpu';run_log([py,HERE/'eval296.py','--out',cpu],dict(env,CUDA_VISIBLE_DEVICES=''),out/'cpu.log')
        if not a.gpu:stage('completed');return 0
        # Parent process may lack optional deps installed in target; child handles all model imports.
        stage('prepare_queries');p=json.loads((HERE/'probes.json').read_text());dump(td/'queries.json',[{'id':q['id'],'query':q['query']} for q in p]);dump(td/'budget.json',prior['budget'])
        sys.path.insert(0,str(ROOT/'tests/dev29'));sys.path.insert(0,str(ROOT/'tools'))
        from prepare_dev29 import prepare
        for key in ('e5','bge'):
            stage('snapshot_'+key);snapshot=prepare(a.cache,key);local=td/'model';shutil.copytree(snapshot,local)
            cmd=[py,HERE/'neural296.py','--key',key,'--catalogue',cpu/'catalogue.json','--queries',td/'queries.json','--budget',td/'budget.json','--out',out/key,'--model',local]
            if key=='bge':cmd+=['--pools',out/'e5/rrf_graph.json']
            try:stage('inference_'+key);run_log(cmd,env,out/(key+'.log'))
            finally:shutil.rmtree(local)
        stage('evaluate_neural');run_log([py,HERE/'score296.py','--out',out],env,out/'neural_metrics.log')
        stage('completed');return 0
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--gpu',action='store_true');p.add_argument('--prior',type=Path);p.add_argument('--cache',type=Path);a=p.parse_args()
    try:raise SystemExit(main(a))
    except Exception:
        a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());traceback.print_exc();raise SystemExit(1)
