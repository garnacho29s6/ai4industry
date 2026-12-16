"""Replay recorded DEV3.0 baseline and E5/BGE ranks. No new model calls.
Tests use a synthetic source manifest; the original report documents real FTReady
binding, but this is not a second live runtime test or independent evaluation.
"""
import argparse,json,hashlib,sys,zipfile,statistics,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tools'):sys.path.insert(0,str(ROOT/p))
from cases30 import build,gold,canonical
from dev30_shadow.integration import RuntimeShadow,raw_id
from fullbook.bridge import blocks,runtime_binding
from sample_parser import split_sample
from run_dev30_gpu import compare
PRIOR_SHA='8225a5e8584b14db3f159f66ef9144c73438df3927c781d9aeb12a19830ddf91'

def run(prior,out):
    out.mkdir(parents=True,exist_ok=True)
    if hashlib.sha256(prior.read_bytes()).hexdigest()!=PRIOR_SHA:raise ValueError('prior report identity')
    old,proof,full=build()
    with zipfile.ZipFile(prior) as z:
        protocol=json.loads(z.read('protocol.json'));http=[json.loads(l) for l in z.read('http.jsonl').splitlines()];nav=json.loads(z.read('neural/navigation.json'));queries=json.loads(z.read('navigation_queries.json'));status=json.loads(z.read('shadow_status.json'));origproof=[json.loads(l) for l in z.read('proofs.jsonl').splitlines()]
    if protocol['fresh_holdout_used'] or protocol['case_digest']!=hashlib.sha256(json.dumps(old+proof,sort_keys=True,ensure_ascii=False).encode()).hexdigest():raise ValueError('case identity')
    if len(http)!=78 or len(origproof)!=362 or len(nav)!=len(queries) or len(nav)!=32:raise ValueError('incomplete prior')
    by={x['id']:x['protected_pool'] for x in nav};qmap={x['id']:x['query'] for x in queries};assert set(by)==set(qmap) and all(k==raw_id(v) for k,v in qmap.items())
    assert all(x['automatic_answer_allowed'] is False for x in nav)
    with tempfile.TemporaryDirectory() as d:
        rt=Path(d);p=rt/'D1_draft/blocks.jsonl';p.parent.mkdir();p.write_text(''.join(json.dumps(dict(b,id=i),ensure_ascii=False)+'\n' for i,b in blocks().items()));(rt/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}));s=RuntimeShadow(runtime_binding(str(rt)),True,True)
        assert s.info['catalogue_sha256']==status['info']['catalogue_sha256'] and s.info['metadata_sha256']==status['info']['metadata_sha256']
        rs=[];ps=[]
        for c,prev in zip(old+full,http):
            assert c['id']==prev['id'] and prev['shadow']['raw_sha256']==raw_id(c['raw']) and prev['expected']==gold(c)
            row=compare(c,s.inspect(c['raw'],prev['response']),prev['response'],canonical,gold);row['original_candidate']=prev['candidate'];row['historical_http_ms']=prev['http_ms']
            (_,kind),stem,opts=split_sample(c['raw']);pool=by.get(raw_id(stem))
            if pool is not None:
                assert qmap[raw_id(stem)]==stem
                a=s.r2p.evaluate(c['raw'],s.binding,pool=pool,budget_ms=200)
                b=s.r2p.evaluate(c['raw'],s.binding,pool=list(dict.fromkeys(pool+s.r2p.retrieve(stem,[] if kind=='true_false' else opts.values()))),budget_ms=200)
                row['prior_neural_pool_only']=a;row['prior_neural_plus_option_lexical']=b
                row['prop32_neural_pool']=s.prop.evaluate(c['raw'],s.binding,pool=pool,budget_ms=200)
                row['prop32_neural_plus_lexical']=s.prop.evaluate(c['raw'],s.binding,pool=list(dict.fromkeys(pool+s.r2p.retrieve(stem,[] if kind=='true_false' else opts.values()))),budget_ms=200)
            rs.append(row)
        for c,prev in zip(proof,origproof):
            assert c['id']==prev['id'] and prev['shadow']['raw_sha256']==raw_id(c['raw']) and prev['expected']==gold(c)
            ps.append(compare(c,s.inspect(c['raw']),None,canonical,gold))
    def stats(rows):
        return {'n':len(rows),'baseline_correct':sum(r['baseline_correct'] for r in rows),'old_shadow_candidates':sum(r['original_candidate'] is not None for r in rows),'new_shadow_candidates':sum(r['candidate'] is not None for r in rows),'counterfactual_correct':sum(r['counterfactual_correct'] for r in rows),'rescues':[r['id'] for r in rows if r['rescue']],'regressions':[r['id'] for r in rows if r['regression']],'new_prop_ids':[r['id'] for r in rows if r['shadow']['route']=='proposition32' and r['candidate'] is not None],'new_r2p_ids':[r['id'] for r in rows if r['shadow']['route']=='retrieval_to_plan' and r['candidate'] is not None],'local_shadow_p50_ms':statistics.median(r['shadow']['latency_ms'] for r in rows)}
    nn=[r for r in rs if 'prior_neural_pool_only' in r]
    def neural_stats(key):
        def val(r):
            c=r[key]['candidate'];return ''.join(sorted(c)) if isinstance(c,list) else c
        return {'queries':len(nn),'correct_candidates':sum(val(r)==r['expected'] and val(r) is not None for r in nn),'wrong_candidates':[r['id'] for r in nn if val(r) is not None and val(r)!=r['expected']],'accepted_ids':[r['id'] for r in nn if val(r) is not None]}
    legacy=stats(rs[:54]);new=stats(rs[54:]);wrong=[r['id'] for r in rs+ps if r['wrong_candidate']]
    summary={'scope':'CPU replay with synthetic binding of same 1630 blocks; previous GPU responses and ranks reused; not new GPU or independent test','prior_sha256':PRIOR_SHA,'legacy54':legacy,'source_led24':new,'proof_only':{'n':len(ps),'correct':sum(r['proof_correct'] for r in ps),'accepted':sum(r['candidate'] is not None for r in ps)},'lexical_only_on_same_32':{'queries':len(nn),'correct_candidates':sum(r['candidate']==r['expected'] and r['shadow']['route']=='retrieval_to_plan' for r in nn)},'neural_pool_only':neural_stats('prior_neural_pool_only'),'neural_plus_option_lexical':neural_stats('prior_neural_plus_option_lexical'),'prop32_neural_pool':neural_stats('prop32_neural_pool'),'prop32_neural_plus_lexical':neural_stats('prop32_neural_plus_lexical'),'wrong_candidates':wrong,'automatic_answer_authorizations':0,'release_promotion':False,'fresh_holdout_used':False,'pass':legacy['baseline_correct']==54 and len(legacy['new_r2p_ids'])>=8 and len(legacy['new_prop_ids'])>=1 and all(r['proof_correct'] for r in ps) and not wrong}
    for fn,rows in [('http_replay.jsonl',rs),('proof_replay.jsonl',ps)]: (out/fn).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2));return summary['pass']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.prior,a.out) else 2)
