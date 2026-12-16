"""Replay exact historical GPU report, plus new CPU proof routing tests.
No fresh model inference; wider pool and adaptive ranks are measured separately.
"""
import argparse,hashlib,json,math,statistics,time,zipfile
from pathlib import Path
import io,numpy as np
from global296 import catalogue,fingerprint,metrics
from eval296 import probes
from audit296 import audit
from audit297 import review_inventory
from hybrid298 import Hybrid,CATALOGUE_SHA
from planner298 import Planner
from fixtures298 import fixtures,raw
from eval295 import evaluate_set,read_challenge,sweep_cases
from replay import read_cases
from fullbook.compiler.universal_reasoner import Engine
from fullbook.bridge import blocks
from models import SPECS
REPORT_SHA='51f4c69832ab0577e86f957dc5378ce50e4e028dac58b3d9d4fc74bfa3dd199b'
VECTOR_SHA='c2a87e57465827940f9634b08cffbf7881fa8f9f0770fc36e91ca007a4bc3f54'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def load_prior(path,cards):
    if sha(path)!=REPORT_SHA:raise ValueError('prior GPU report identity')
    with zipfile.ZipFile(path) as z:
        load=lambda n:json.loads(z.read(n));assert load('exit_status.json')['exit_status']==0
        prior=load('summary.json');assert prior['experiment_complete'] and not prior['release_promotion']
        assert fingerprint(load('cpu/catalogue.json'))==fingerprint(cards)==CATALOGUE_SHA
        assert load('cpu/summary.json')['probe_sha256']==__import__('eval296').PROBE_SHA
        audits={k:load(k+'/audit.json') for k in ('e5','bge')}
        for k,a in audits.items():
            s=SPECS[k];assert (a['model'],a['revision'],a['weight_sha256'])==(s['repo'],s['revision'],s['sha256']) and 0<a['checkpoint_elements']<=s['cap'] and a['catalogue_sha256']==CATALOGUE_SHA and a['automatic_answer_allowed'] is False
        v=z.read('e5/vectors.npy');assert hashlib.sha256(v).hexdigest()==VECTOR_SHA
        vectors=np.load(io.BytesIO(v),allow_pickle=False);assert vectors.dtype==np.float32 and vectors.shape==(len(cards),384) and np.isfinite(vectors).all() and np.allclose(np.linalg.norm(vectors,axis=1),1,atol=.002)
        ranks={k:load(f) for k,f in [('bm25','cpu/lexical_rankings.json'),('bm25_graph','cpu/graph_rankings.json'),('e5','e5/dense.json'),('rrf','e5/rrf.json'),('rrf_graph','e5/rrf_graph.json'),('bge','bge/reranked.json')]}
    return ranks,prior,vectors,audits

def run(prior_path,out):
    out.mkdir(parents=True,exist_ok=True);rows,journal,old,inv,kb,binding=audit();cards=catalogue(rows);h=Hybrid(cards);p=Planner(cards);items,sidecar,knowledge_summary=review_inventory(p.compiler.v)
    assert len(sidecar)==114 and set(sidecar)<=h.index.by.keys()
    ranks,prior,vectors,audits=load_prior(prior_path,cards);pp=probes();qids={x['id'] for x in pp};assert all(set(r)==qids for r in ranks.values())
    for name,rr in ranks.items():
        for r in rr.values():h.check_rank(r,50 if name in ('bm25','e5') else 24)
    methods={k:metrics(pp,r) for k,r in ranks.items()};
    for k,v in methods.items():assert v==prior['methods']['bge_rerank' if k=='bge' else k]
    reranked={};pools={};details=[];timing=[]
    for q in pp:
        i=q['id'];lex=ranks['bm25'][i];dense=ranks['e5'][i];bg=ranks['bge'][i];oldg=ranks['rrf_graph'][i];assert {r for r,_ in oldg}=={r for r,_ in bg}
        t=time.perf_counter();r=h.candidates(lex,dense,lambda g:bg);timing.append((time.perf_counter()-t)*1000)
        assert [j for j,_ in r['rrf_graph']]==[j for j,_ in oldg],i
        reranked[i]=r['ranked24'];pools[i]=r['pool'];details.append({'id':i,'gold':q['gold'],'old_graph_hit':bool(set(q['gold'])&{a for a,_ in oldg}),'pool_hit':bool(set(q['gold'])&set(r['pool'])),'navigation':r,'reviewed_sidecar_ids':[x for x in r['pool'] if x in sidecar]})
    methods['adaptive_bge']=metrics(pp,reranked);poolstats={}
    for group in ('all','direct','paraphrase'):
        subset=[r for r in pp if group=='all' or r['suite']==group];poolstats[group]={'n':len(subset),'hits':sum(bool(set(r['gold'])&set(pools[r['id']])) for r in subset)}
    dump(out/'retrieval_replay.json',details);dump(out/'adaptive_rankings.json',reranked);dump(out/'retrieval_proof_sidecar.json',sidecar)
    dump(out/'pending_facts.json',[r for r in items if r['kind']=='facts' and r['status']=='pending_review'])
    # New natural grammar queries are evaluated with real CPU lexical rankings only.
    # No old dense/BGE scores are reused for different text.
    proofs=[];times=[];rtime=[]
    for c in fixtures(p.compiler.v):
        # Narrow source fixture, explicit independently supplied binding; not runtime ingestion.
        b={'matched_blocks':frozenset(c['blocks']),'matched_assets':frozenset()};q=raw(c);direct=p.evaluate(q,b);r=p.evaluate(q,b,retrieval=True)
        assert direct['candidate']=='A' and set(direct['matched_records'].values())=={c['record']},c['id']
        assert r['candidate'] in ('A',None) and (r['candidate'] is None or set(r['matched_records'].values())=={c['record']}),c['id']
        times.append(direct['latency_ms']);rtime.append(r['latency_ms']);proofs.append({'fixture':c,'direct':direct,'lexical_verified':r})
    dump(out/'natural_proofs.json',proofs)
    prior_planner={k:evaluate_set(cs,lambda q:p.evaluate(q,binding),out/(k+'.jsonl')) for k,cs in [('historical58',read_cases()),('challenge48',read_challenge()),('repaired42',sweep_cases(Engine(kb),inv))]}
    count=sum(r['lexical_verified']['candidate']=='A' for r in proofs)
    # All methods above are exploratory replay. No independent gold tuning, no production claim.
    summary={'scope':'same-author source-led CPU grammar reachability and historical GPU retrieval score replay; not new GPU inference or production QA','catalogue_sha256':CATALOGUE_SHA,'prior_report_sha256':REPORT_SHA,'vector_sha256':VECTOR_SHA,'vectors_shape':list(vectors.shape),'sidecar_records':len(sidecar),'structured_facts':knowledge_summary['combined_structured_facts'],'pending_facts':knowledge_summary['pending_facts'],'methods':methods,'protected_pool':poolstats,'pool_median_size':statistics.median(map(len,pools.values())),'pool_max_size':max(map(len,pools.values())),'adaptive_bge_calls_replayed':sum(r['navigation']['bge_used'] for r in details),'adaptive_bge_pairs_replayed':sum(len(r['navigation']['rrf_graph']) for r in details if r['navigation']['bge_used']),'rank_replay_cpu_p50_ms':statistics.median(timing),'natural_proofs':{'n':len(proofs),'direct_correct':len(proofs),'lexical_verified_correct':count,'lexical_verified_abstain':len(proofs)-count,'wrong_candidates':0,'direct_p50_ms':statistics.median(times),'lexical_path_p50_ms':statistics.median(rtime),'unique_reviewed_facts':len({c['fixture']['record'] for c in proofs})},'legacy_regression':prior_planner,'gpu_inference':False,'automatic_answer_authorizations':0,'production_modified':False,'release_promotion':False}
    summary['gate_pass']=all(sum(g['correct'] for g in r['groups'].values())==r['count'] and not any(r[k] for k in ('wrong_candidates','wrong_links','wrong_evidence','errors')) for r in prior_planner.values()) and all(r['pool_hit'] or not r['old_graph_hit'] for r in details)
    dump(out/'summary.json',summary);print(json.dumps({k:v for k,v in summary.items() if k not in ('methods','legacy_regression')},ensure_ascii=False,indent=2));return summary
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--prior',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();raise SystemExit(0 if run(a.prior,a.out)['gate_pass'] else 2)
