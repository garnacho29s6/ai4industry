"""GPU worker sees only hashed query IDs, hypothesis text and pinned model.
No expected answers, truth labels, source binding, record IDs or proof decisions.
"""
import argparse,json,math,time,statistics,hashlib
from pathlib import Path
import numpy as np
from models import Encoder
from neural296 import embed,rerank
from abi293 import dump

def main(a):
    import torch
    cards=json.loads(a.cards.read_text());qs=json.loads(a.queries.read_text());budget=json.loads(a.budget.read_text());out=a.out;out.mkdir(parents=True,exist_ok=True)
    for rows,key in [(cards,'text'),(qs,'query')]:
        assert rows and len({x['id'] for x in rows})==len(rows) and all(set(x)=={'id',key} and x['id']==hashlib.sha256(x[key].encode()).hexdigest() and 0<len(x[key])<=1200 for x in rows)
    assert len(cards)<=256 and len(qs)<=512
    by={x['id']:x for x in cards};torch.cuda.reset_peak_memory_stats();m=Encoder(a.model,a.key,budget,558842882+(600000000 if a.key=='e5' else 130000000));lat=[];rank={};audit=dict(m.audit,automatic_answer_allowed=False,query_count=len(qs),hypothesis_count=len(cards),scope='proposal ranks only; no gold or proof',catalogue_sha256=hashlib.sha256(json.dumps(cards,sort_keys=True,ensure_ascii=False).encode()).hexdigest())
    if a.key=='e5':
        t=time.perf_counter();v,tr=embed(m,[x['text'] for x in cards],'passage: ');assert tr==0; audit['index_build_ms']=(time.perf_counter()-t)*1000;np.save(out/'vectors.npy',v,allow_pickle=False);audit['index_bytes']=v.nbytes
        for q in qs:
            t=time.perf_counter();e,tr=embed(m,[q['query']],'query: ');assert tr==0; scores=v@e[0];rank[q['id']]=sorted([(c['id'],float(s)) for c,s in zip(cards,scores)],key=lambda x:(-x[1],x[0]))[:24];lat.append((time.perf_counter()-t)*1000)
    else:
        pools=json.loads(a.pools.read_text());assert set(pools)=={q['id'] for q in qs}
        for q in qs:
            ids=[i for i,_ in pools[q['id']]];assert 1<=len(ids)<=24 and len(ids)==len(set(ids)) and set(ids)<=by.keys();t=time.perf_counter();r,tr=rerank(m,q['query'],[by[i] for i in ids]);assert tr==0;rank[q['id']]=r;lat.append((time.perf_counter()-t)*1000)
    assert all(math.isfinite(s) for r in rank.values() for _,s in r);dump(out/'ranks.json',rank);audit.update(query_p50_ms=statistics.median(lat),query_max_ms=max(lat),peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved());dump(out/'audit.json',audit);print(a.key,'queries',len(qs),'p50',audit['query_p50_ms'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--key',choices=['e5','bge'],required=True)
    for x in ('cards','queries','budget','out','model'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--pools',type=Path);main(p.parse_args())
