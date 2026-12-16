"""Optional GPU sequential navigation-only replay. Run after FTReady server stops.
Never passes answer labels, option strings, fixture IDs, proof IDs or binding to encoders.
Original catalogue vectors are verified against the pinned successful report.
"""
import argparse,hashlib,json,os,sys,tempfile,shutil,zipfile,statistics,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PATHS=('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tests/dev297','tests/dev298','tests/dev299','tests/dev299p','tools')
for x in PATHS:sys.path.insert(0,str(ROOT/x))
from abi293 import isolated_dependencies,dump
from run296 import run_log
from replay298 import load_prior
from audit296 import audit
from global296 import catalogue
from unified299p import UnifiedPlanner
from prepare_dev29 import prepare
from models import SPECS

def run(a):
    out=a.out;out.mkdir(parents=True,exist_ok=True);q=json.loads(a.queries.read_text());health=json.loads(a.health.read_text());budget=dict(health['budget']);assert health['ready'] and budget['checkpoint_budget_pass'] and budget['limit']<=7_000_000_000
    assert len(q)<=78 and len({x['id'] for x in q})==len(q) and all(set(x)=={'id','query'} and x['id']==hashlib.sha256(x['query'].encode()).hexdigest() and 0<len(x['query'])<=1500 for x in q)
    if not q:dump(out/'summary.json',{'complete':True,'queries':0,'scope':'no eligible unresolved text queries','automatic_answer_authorizations':0});return
    cards=catalogue(audit()[0]);load_prior(a.prior,cards);p=UnifiedPlanner(cards);h=p.p.hybrid
    # Reserve historical reader count and other encoder caps even though they are NOT resident.
    budget['dev28_reader']={'checkpoint_elements':558842882};assert budget['budgeted_elements']+558842882+sum(s['cap'] for s in SPECS.values())<=budget['limit']
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/x) for x in PATHS),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='2',PYTHONUNBUFFERED='1');env.pop('PYTHONHOME',None)
    with tempfile.TemporaryDirectory(prefix='dev30-neural-') as td:
        td=Path(td);py,target=isolated_dependencies(ROOT,td,out);env['PYTHONPATH']+=os.pathsep+str(target)
        run_log([py,ROOT/'tests/dev296/gpu_smoke.py',out/'host_active_imports.json'],env,out/'runtime_import_check.log')
        dump(td/'catalogue.json',cards);dump(td/'budget.json',budget);dump(td/'queries.json',q)
        with zipfile.ZipFile(a.prior) as z:(td/'vectors.npy').write_bytes(z.read('e5/vectors.npy'))
        for key in ('e5','bge'):
            queries=td/'queries.json';args=['--key',key,'--catalogue',td/'catalogue.json','--queries',queries,'--budget',td/'budget.json','--out',out/key,'--model',td/'model']
            if key=='e5':args+=['--vectors',td/'vectors.npy']
            else:
                dense=json.loads((out/'e5/ranks.json').read_text());pools={i:r['navigation']['rrf_graph'] for i,r in dense.items() if r['navigation']['bge_requested']};qs=[x for x in q if x['id'] in pools]
                if not qs:(out/'bge').mkdir();dump(out/'bge/ranks.json',{});continue
                dump(td/'bge_queries.json',qs);dump(td/'pools.json',pools);args[args.index('--queries')+1]=td/'bge_queries.json';args+=['--pools',td/'pools.json']
            snapshot=prepare(a.cache,key);shutil.copytree(snapshot,td/'model')
            try:run_log([py,ROOT/'tests/dev298/neural298.py',*args],env,out/(key+'.log'))
            finally:shutil.rmtree(td/'model')
    dense=json.loads((out/'e5/ranks.json').read_text());bge=json.loads((out/'bge/ranks.json').read_text());assert set(dense)=={x['id'] for x in q} and set(bge)=={i for i,r in dense.items() if r['navigation']['bge_requested']}
    for key,n in [('e5',len(dense)),('bge',len(bge))]:
        if not n:continue
        v=json.loads((out/key/'audit.json').read_text());s=SPECS[key];assert v['model']==s['repo'] and v['revision']==s['revision'] and v['weight_sha256']==s['sha256'] and v['query_count']==n and v['device']=='cuda' and v['automatic_answer_allowed'] is False
    nav=[]
    for x in q:
        i=x['id'];r=dense[i];n=h.candidates(r['lex'],r['dense'],(lambda _:bge[i]) if i in bge else None);meta=p.metadata_index.lexical(x['query'],k=24);pool=list(dict.fromkeys(n['pool']+[j for j,_ in meta]));assert len(pool)<=106
        nav.append({'id':i,'navigation':n,'metadata_rank24':meta,'protected_pool':pool,'candidate':None,'automatic_answer_allowed':False})
    dump(out/'navigation.json',nav);dump(out/'summary.json',{'complete':True,'queries':len(q),'e5_calls':len(dense),'bge_calls':len(bge),'pool_p50':statistics.median(len(x['protected_pool']) for x in nav),'scope':'sequential GPU navigation after actual FTReady HTTP requests; no gold evidence for unresolved queries, no accuracy claim or answer changes; original vectors only; metadata BM25 union','automatic_answer_authorizations':0,'historical_reader_reserved_elements':558842882,'resident_together':False})
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('queries','health','prior','cache','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    try:run(a)
    except Exception:a.out.mkdir(parents=True,exist_ok=True);(a.out/'failure.txt').write_text(traceback.format_exc());raise
