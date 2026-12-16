"""Fresh GPU retrieval on compiler stems only. Reuse exact verified E5 vectors.
Workers never receive claims, options, proof keys, or gold IDs.
"""
import argparse,json,time,statistics,hashlib
from pathlib import Path
import numpy as np
from hybrid298 import Hybrid,CATALOGUE_SHA
from replay298 import VECTOR_SHA
from neural296 import embed,rerank
from models import Encoder
from abi293 import dump

def worker(a):
    import torch
    cards=json.loads(a.catalogue.read_text());queries=json.loads(a.queries.read_text());budget=json.loads(a.budget.read_text());h=Hybrid(cards)
    if any(set(q)!={'id','query'} or type(q['query']) is not str or not 0<len(q['query'])<=1500 for q in queries) or len({q['id'] for q in queries})!=len(queries):raise ValueError('query-only contract')
    out=a.out;out.mkdir(parents=True,exist_ok=True);torch.cuda.reset_peak_memory_stats();m=Encoder(a.model,a.key,budget,budget['dev28_reader']['checkpoint_elements']+(600_000_000 if a.key=='e5' else 130_000_000));lat=[];results={};trunc=0
    if a.key=='e5':
        if hashlib.sha256(a.vectors.read_bytes()).hexdigest()!=VECTOR_SHA:raise ValueError('vector identity')
        vectors=np.load(a.vectors,allow_pickle=False);assert vectors.shape==(len(cards),384) and vectors.dtype==np.float32 and np.isfinite(vectors).all() and np.allclose(np.linalg.norm(vectors,axis=1),1,atol=.002)
        for q in queries:
            t=time.perf_counter();v,n=embed(m,[q['query']],'query: ');trunc+=n;dense=h.index.dense(v[0],vectors);lex=h.index.lexical(q['query']);nav=h.candidates(lex,dense);results[q['id']]={'lex':lex,'dense':dense,'navigation':nav};lat.append((time.perf_counter()-t)*1000)
        dump(out/'ranks.json',results)
    else:
        pools=json.loads(a.pools.read_text());assert set(pools)=={q['id'] for q in queries}
        for q in queries:
            pool=h.check_rank(pools[q['id']],24);t=time.perf_counter();rr,n=rerank(m,q['query'],[cards[h.index.by[i]] for i,_ in pool]);trunc+=n;results[q['id']]=rr;lat.append((time.perf_counter()-t)*1000)
        dump(out/'ranks.json',results)
    audit=dict(m.audit,catalogue_sha256=CATALOGUE_SHA,query_count=len(queries),query_p50_ms=statistics.median(lat) if lat else None,truncated=trunc,peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),automatic_answer_allowed=False)
    dump(out/'audit.json',audit);print('DEV298',a.key,json.dumps(audit),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--key',choices=['e5','bge'],required=True)
    for n in ('catalogue','queries','budget','model','out','vectors','pools'):p.add_argument('--'+n,type=Path,required=n not in ('vectors','pools'))
    worker(p.parse_args())
