import argparse,json,math
from pathlib import Path
from global296 import metrics
from eval296 import probes,dump
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out;p=probes();load=lambda x:json.loads((o/x).read_text())
    cpu=load('cpu/summary.json');ranks={k:load(f) for k,f in [('bm25','cpu/lexical_rankings.json'),('bm25_graph','cpu/graph_rankings.json'),('e5','e5/dense.json'),('rrf','e5/rrf.json'),('rrf_graph','e5/rrf_graph.json'),('bge_rerank','bge/reranked.json')]}
    assert cpu['cpu_gate'] is True
    ids={c['id'] for c in load('cpu/catalogue.json')};qids={q['id'] for q in p}
    for method,rr in ranks.items():
        assert set(rr)==qids,method
        for rank in rr.values():
            assert len(rank)==len({i for i,_ in rank}) and all(i in ids and math.isfinite(s) for i,s in rank),method
    # Reranking may reorder but never invent a candidate or add authorization.
    for q in p:
        x=q['id'];assert {i for i,_ in ranks['bge_rerank'][x]}=={i for i,_ in ranks['rrf_graph'][x]}
    audits={k:load(k+'/audit.json') for k in ('e5','bge')};assert all(v['catalogue_sha256']==cpu['catalogue_sha256'] for v in audits.values());total=4812850752+558842882+sum(v['checkpoint_elements'] for v in audits.values());assert total<=7_000_000_000
    s={'experiment_complete':True,'scope':'source-led retrieval, same-author paraphrases, no holdout or answer inference; historical baseline budget not current resident measurement','methods':{k:metrics(p,v) for k,v in ranks.items()},'audits':audits,'historical_combined_checkpoint_elements':total,'automatic_answer_authorizations':0,'release_promotion':False};base=s['methods']['bm25']['suites'];s['exploratory_retrieval_gate']={k:(m['suites']['paraphrase']['hit_at_10']>base['paraphrase']['hit_at_10'] and m['suites']['direct']['hit_at_10']>=base['direct']['hit_at_10']) for k,m in s['methods'].items() if k not in ('bm25','bm25_graph')};dump(o/'summary.json',s);print(json.dumps(s,ensure_ascii=False,indent=2))
