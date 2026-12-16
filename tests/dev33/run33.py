"""Optional isolated GPU hypothesis-ranking experiment; no Docker/Qwen.
CPU contracts and proof evaluation always run. GPU is a diagnostic, not release gate.
"""
import argparse,os,sys,tempfile,shutil,json,traceback,fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PATHS=('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tools')
for p in PATHS:sys.path.insert(0,str(ROOT/p))
from abi293 import isolated_dependencies
from run296 import run_log
from prepare_dev29 import prepare
from models import SPECS

def main(a):
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/p) for p in PATHS),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='2',PYTHONUNBUFFERED='1');env.pop('PYTHONHOME',None)
    def stage(name):print('STAGE',name,flush=True);(out/'stage.txt').write_text(name+'\n')
    stage('verify_source');run_log([sys.executable,ROOT/'tools/verify_source.py'],env,out/'source.log')
    with tempfile.TemporaryDirectory(prefix='dev33-') as td:
        td=Path(td);py=sys.executable
        if a.gpu:
            if a.cache is None:raise ValueError('GPU mode requires --cache')
            lock=open('/content/ai4i-qa3.lock' if Path('/content').is_dir() else '/tmp/ai4i-qa3.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            stage('isolated_dependencies');py,target=isolated_dependencies(ROOT,td,out);env['PYTHONPATH']+=os.pathsep+str(target)
            stage('tiny_gpu_smoke');run_log([py,ROOT/'tests/dev296/gpu_smoke.py',out/'host_active_imports.json'],env,out/'runtime_import_check.log')
        stage('cpu_contracts');run_log([py,HERE/'test_dev33.py'],dict(env,CUDA_VISIBLE_DEVICES=''),out/'contracts.log')
        stage('cpu_replay');args=['--prior',a.prior,'--out',out];run_log([py,HERE/'eval33.py',*args],dict(env,CUDA_VISIBLE_DEVICES=''),out/'cpu.log')
        if not a.gpu:stage('completed');return 0
        for key in ('e5','bge'):
            stage('snapshot_'+key);local=td/'model';shutil.copytree(prepare(a.cache,key),local)
            cmd=[py,HERE/'worker33.py','--key',key,'--cards',out/'hypotheses.json','--queries',out/'queries.json','--budget',out/'budget.json','--model',local,'--out',out/key]
            if key=='bge':cmd+=['--pools',out/'e5/ranks.json']
            try:stage('inference_'+key);run_log(cmd,env,out/(key+'.log'))
            finally:shutil.rmtree(local)
            audit=json.loads((out/key/'audit.json').read_text());spec=SPECS[key];assert audit['model']==spec['repo'] and audit['revision']==spec['revision'] and audit['weight_sha256']==spec['sha256']
        stage('score_gpu');run_log([py,HERE/'eval33.py',*args,'--gpu'],dict(env,CUDA_VISIBLE_DEVICES=''),out/'gpu_score.log');stage('completed');return 0
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--cache',type=Path);p.add_argument('--gpu',action='store_true');a=p.parse_args()
    try:raise SystemExit(main(a))
    except Exception:
        a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());traceback.print_exc();raise SystemExit(1)
