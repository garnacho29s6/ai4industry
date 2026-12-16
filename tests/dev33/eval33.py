"""Compare DEV3.2, deterministic normalization, lexical proposals and optional GPU ranks.
Historical Qwen responses reused with pinned report. Synthetic binding only locally.
"""
import argparse,json,hashlib,sys,zipfile,time,statistics,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tests/dev32','tools'):sys.path.insert(0,str(ROOT/p))
from cases30 import build,gold,canonical
from fullbook.bridge import blocks,runtime_binding
from dev30_shadow.integration import RuntimeShadow,raw_id
from dev30_shadow.neural33 import NeuralShadow
from sample_parser import split_sample
from challenge33 import CASES,BAD,FREE,FREE_ATOMS
from run_dev30_gpu import compare
PRIOR_SHA='8225a5e8584b14db3f159f66ef9144c73438df3927c781d9aeb12a19830ddf91'
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
def evaluate(prior,out,gpu=False):
    out.mkdir(parents=True,exist_ok=True)
    if hashlib.sha256(prior.read_bytes()).hexdigest()!=PRIOR_SHA:raise ValueError('prior identity')
    old,proof,full=build()
    with zipfile.ZipFile(prior) as z:
        protocol=json.loads(z.read('protocol.json'));http=[json.loads(l) for l in z.read('http.jsonl').splitlines()];health=json.loads(z.read('health.json'))
    assert not protocol['fresh_holdout_used'] and protocol['case_digest']==hashlib.sha256(json.dumps(old+proof,sort_keys=True,ensure_ascii=False).encode()).hexdigest() and len(http)==78
    budget=health['budget'];assert health['ready'] and budget['checkpoint_budget_pass'] and budget['budgeted_elements']==4812850752 and budget['limit']==7000000000
    # No additional reader checkpoint loaded; preserve conservative historical reserve.
    dump(out/'budget.json',budget)
    with tempfile.TemporaryDirectory() as d:
        rt=Path(d);p=rt/'D1_draft/blocks.jsonl';p.parent.mkdir();p.write_text(''.join(json.dumps(dict(b,id=i),ensure_ascii=False)+'\n' for i,b in blocks().items()));(rt/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}));s=RuntimeShadow(runtime_binding(str(rt)),True,True);n=NeuralShadow(s);planner=n.planner
        allcases=[]
        for c,prev in zip(old+full,http):
            assert c['id']==prev['id'] and prev['shadow']['raw_sha256']==raw_id(c['raw']) and prev['expected']==gold(c)
            allcases.append((c['id'],'legacy54' if len(allcases)<54 else 'source_led24',c['raw'],gold(c),prev['response'],c))
        allcases.extend((f'dev33-{i:03d}','development26',q,g,None,None) for i,(q,g) in enumerate(CASES))
        allcases.extend((f'dev33-free-{i:03d}','free_paraphrase12',q,g,None,None) for i,(q,g) in enumerate(FREE))
        allcases.extend((f'dev33-bad-{i:03d}','adversarial20',q,None,None,None) for i,q in enumerate(BAD))
        allcases.extend((c['id'],'mandatory_abstention44',c['raw'],None,None,None) for c in proof if gold(c) is None)
        assert sum(x[1]=='mandatory_abstention44' for x in allcases)==44
        prepared=[];queries={}
        for i,suite,q,g,b,c in allcases:
            r=s.inspect(q,b);qs={}
            if r['candidate'] is None and 'visual' not in str(r.get('reason','')).lower():
                try:qs=planner.prepare(q)[3]
                except ValueError:pass
            queries.update(qs);prepared.append((i,suite,q,g,b,c,r,qs))
        cards=list(planner.cards.values());dump(out/'hypotheses.json',cards);dump(out/'queries.json',[{'id':i,'query':q} for i,q in sorted(queries.items())]);assert len(queries)<=512
        modes=['normalized_exact','lexical1','lexical3','lexical8','lexical24'];rankings={}
        if gpu:
            for k in ('e5','bge'):
                audit=json.loads((out/k/'audit.json').read_text());assert audit['catalogue_sha256']==planner.fingerprint and audit['query_count']==len(queries) and audit['device']=='cuda' and audit['automatic_answer_allowed'] is False
                rankings[k]=json.loads((out/k/'ranks.json').read_text());assert set(rankings[k])==set(queries)
            modes+=['e5_1','e5_3','e5_8','e5_24','bge_1','bge_3','bge_8','protected_neural8']
        def pool(mode,i,q):
            if mode=='normalized_exact':return planner.exact_pool(q)
            if mode.startswith('lexical'):return planner.lexical(q,int(mode[7:]))
            if mode=='protected_neural8':return list(dict.fromkeys([v for v,_ in rankings['e5'][i][:8]]+[v for v,_ in rankings['bge'][i][:8]]))
            k,num=mode.split('_');return [v for v,_ in rankings[k][i][:int(num)]]
        topic_hits={}
        # Topic retrieval for free paraphrases is deliberately separate from proof.
        atoms={i:planner.prop.surfaces[c['text']][1] for i,c in planner.cards.items()}
        for mode in modes:
            ranks=[]
            for ix,(q,g) in enumerate(FREE):
                _,_,_,qs=planner.prepare(q);assert len(qs)==1
                j,x=next(iter(qs.items()));pids=pool(mode,j,x)
                ranks.append(next((r+1 for r,id in enumerate(pids) if atoms[id]==FREE_ATOMS[ix]),None))
            topic_hits[mode]={'hit_count':sum(r is not None for r in ranks),'n':len(ranks),'first_matching_rank':ranks,'scope':'atom identity only; ignores polarity; no proof'}
        rows=[]
        for i,suite,q,g,b,c,r,qs in prepared:
            row={'id':i,'suite':suite,'expected':g,'raw_sha256':raw_id(q),'dev32':r,'query_ids':sorted(qs)}
            if c is not None:row['baseline']=compare(c,r,b,canonical,gold)
            for mode in modes:
                pp={j:pool(mode,j,x) for j,x in qs.items()};row[mode]=n.inspect(q,pp,b,existing=r) if qs else r
            rows.append(row)
        # Existing 362 probes tested with neural second-stage only if unresolved;
        # no added proposals for mandatory abstention, report exact prior regression.
        preg=[(c['id'],s.inspect(c['raw'])['candidate']==gold(c)) for c in proof]
    def metrics(group,mode):
        rr=[r for r in rows if r['suite']==group];accepted=[r for r in rr if r[mode]['candidate'] is not None];return {'n':len(rr),'accepted':len(accepted),'correct_candidates':sum(r[mode]['candidate']==r['expected'] for r in accepted),'correct_with_abstention':sum(r[mode]['candidate']==r['expected'] for r in rr),'wrong_ids':[r['id'] for r in accepted if r[mode]['candidate']!=r['expected']],'new_candidates':sum(r['dev32']['candidate'] is None for r in accepted),'p50_proof_pipeline_ms_excludes_encoder':statistics.median(r[mode]['latency_ms'] for r in rr)}
    stats={group:{mode:metrics(group,mode) for mode in ['dev32']+modes} for group in ['legacy54','source_led24','development26','free_paraphrase12','adversarial20','mandatory_abstention44']}
    summary={'scope':'CPU proof replay with synthetic source binding; source-led DEV challenge authored after reviewed grammar, not independent holdout; GPU hypothesis ranks only if enabled','hypothesis_count':len(cards),'unique_leaf_queries':len(queries),'catalogue_sha256':planner.fingerprint,'metrics':stats,'free_paraphrase_topic_retrieval':topic_hits,'legacy_proof_regression':{'correct':sum(v for _,v in preg),'n':len(preg)},'gpu_inference':gpu,'fresh_holdout_used':False,'automatic_answer_authorizations':0,'release_promotion':False}
    summary['pass']=all(not m['wrong_ids'] for g in stats.values() for m in g.values()) and summary['legacy_proof_regression']['correct']==362 and stats['development26']['normalized_exact']['correct_candidates']==26
    dump(out/('summary_gpu.json' if gpu else 'summary_cpu.json'),summary);(out/('rows_gpu.jsonl' if gpu else 'rows_cpu.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));print(json.dumps(summary,ensure_ascii=False,indent=2));return summary['pass']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--gpu',action='store_true');a=p.parse_args();raise SystemExit(0 if evaluate(a.prior,a.out,a.gpu) else 2)
