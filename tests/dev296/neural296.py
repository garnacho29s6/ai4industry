"""Sequential pinned-model global retrieval. Worker receives query text, never gold labels.
No model can authorize a proof. E5 embedding index uses all cards; BGE sees <=24 candidates.
"""
import argparse,json,time,math,statistics
from pathlib import Path
import numpy as np
from global296 import Index,fingerprint
from models import Encoder,mean_pool
from abi293 import dump

def embed(m,texts,prefix,batch=32):
    import torch
    rows=[];trunc=0
    for start in range(0,len(texts),batch):
        t=[prefix+x for x in texts[start:start+batch]]
        sizes=m.tokenizer(t,padding=False,truncation=False,return_length=True,verbose=False)['length'];trunc+=sum(n>256 for n in sizes)
        inp=m.tokenizer(t,padding=True,truncation=True,max_length=256,return_tensors='pt');inp={k:v.to(m.device) for k,v in inp.items()}
        with torch.inference_mode(): e=mean_pool(m.model(**inp).last_hidden_state,inp['attention_mask'])
        rows.append(e.cpu().numpy().astype(np.float32));
    a=np.concatenate(rows,axis=0)
    if not np.isfinite(a).all() or a.shape!=(len(texts),384) or not np.allclose(np.linalg.norm(a,axis=1),1,atol=.002):raise ValueError('embedding contract')
    return a,trunc

def rerank(m,query,cards):
    import torch
    if not 1<=len(cards)<=24:raise ValueError('pair budget')
    result=[];trunc=0
    for start in range(0,len(cards),8):
        batch=cards[start:start+8];text=[x['text'] for x in batch]
        sizes=m.tokenizer([query]*len(text),text,padding=False,truncation=False,return_length=True,verbose=False)['length'];trunc+=sum(n>512 for n in sizes)
        inp=m.tokenizer([query]*len(text),text,padding=True,truncation='only_second',max_length=512,return_tensors='pt');inp.pop('token_type_ids',None);inp={k:v.to(m.device) for k,v in inp.items()}
        with torch.inference_mode():raw=m.model(**inp).logits.float().cpu().numpy()
        if raw.shape!=(len(batch),1) or not np.isfinite(raw).all():raise ValueError('rerank logits')
        result.extend((x['id'],float(v)) for x,v in zip(batch,raw[:,0]))
    return sorted(result,key=lambda x:(-x[1],x[0])),trunc


def worker(a):
    import torch
    cards=json.loads(a.catalogue.read_text());queries=json.loads(a.queries.read_text());budget=json.loads(a.budget.read_text())
    if any(set(q)!={'id','query'} for q in queries) or len({q['id'] for q in queries})!=len(queries):raise ValueError('query-only worker contract')
    assert all(c['automatic_answer_allowed'] is False and c['navigation_only'] for c in cards)
    idx=Index(cards);out=a.out;out.mkdir(parents=True,exist_ok=True);torch.cuda.reset_peak_memory_stats()
    # Reserve the other encoder's audited cap, so combined configuration remains under historical budget.
    other_cap=600_000_000 if a.key=='e5' else 130_000_000
    m=Encoder(a.model,a.key,budget,budget['dev28_reader']['checkpoint_elements']+other_cap)
    audit=dict(m.audit,catalogue_sha256=fingerprint(cards),combined_budget_includes_other_encoder_cap=other_cap,production_binding=False,automatic_answer_allowed=False);dump(out/'audit.json',audit)
    lat=[];trunc=0
    if a.key=='e5':
        t=time.perf_counter();vectors,trunc=embed(m,[c['text'] for c in cards],'passage: ');audit['index_build_ms']=(time.perf_counter()-t)*1000;audit['passage_truncated']=trunc;audit['index_bytes']=vectors.nbytes
        np.save(out/'vectors.npy',vectors,allow_pickle=False);rankings={};fused={};expanded={};qtr=0
        for q in queries:
            t=time.perf_counter();v,n=embed(m,[q['query']],'query: ');qtr+=n;dense=idx.dense(v[0],vectors);lex=idx.lexical(q['query']);r=idx.fusion(lex,dense,k=24);g=idx.expand(r,lex,k=24);rankings[q['id']]=dense;fused[q['id']]=r;expanded[q['id']]=g;lat.append((time.perf_counter()-t)*1000)
            print('E5',q['id'],g[0][0] if g else None,flush=True)
        dump(out/'dense.json',rankings);dump(out/'rrf.json',fused);dump(out/'rrf_graph.json',expanded);audit['query_truncated']=qtr
    else:
        pools=json.loads(a.pools.read_text());rankings={}
        for q in queries:
            pool=pools[q['id']];ids=[i for i,_ in pool];assert len(ids)==len(set(ids)) and 1<=len(ids)<=24
            t=time.perf_counter();rank,n=rerank(m,q['query'],[cards[idx.by[i]] for i in ids]);lat.append((time.perf_counter()-t)*1000);trunc+=n;rankings[q['id']]=rank;print('BGE',q['id'],rank[0][0],flush=True)
        dump(out/'reranked.json',rankings);audit['pairs_truncated']=trunc;audit['pairs']=sum(len(v) for v in rankings.values())
    audit.update(query_p50_ms=statistics.median(lat),query_max_ms=max(lat),peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved());dump(out/'audit.json',audit)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--key',choices=['e5','bge'],required=True)
    for n in ('catalogue','queries','budget','out','model','pools'):p.add_argument('--'+n,type=Path,required=n!='pools')
    worker(p.parse_args())
