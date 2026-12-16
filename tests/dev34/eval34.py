"""Gate evaluation on immutable prior GPU responses and local synthetic binding."""
import argparse,sys,json,hashlib,zipfile,statistics,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tests/dev32','tests/dev33','tools'):sys.path.insert(0,str(ROOT/p))
from test_dev32 import Tests as Prior
from cases30 import build,gold,canonical
from cases34 import DEV,BAD,build_dev
from dev30_shadow.gate34 import authorize,ReliabilityGate
from dev30_shadow.integration import raw_id
from run_dev32_gpu import compare
from challenge33 import CASES,FREE,BAD as BAD33
PRIOR_SHA='8225a5e8584b14db3f159f66ef9144c73438df3927c781d9aeb12a19830ddf91'

def run(prior,out):
    out.mkdir(parents=True,exist_ok=True)
    if hashlib.sha256(prior.read_bytes()).hexdigest()!=PRIOR_SHA:raise ValueError('prior identity')
    with zipfile.ZipFile(prior) as z:
        protocol=json.loads(z.read('protocol.json'));http=[json.loads(x) for x in z.read('http.jsonl').splitlines()]
    old,proof,full=build();assert protocol['fresh_holdout_used'] is False and protocol['case_digest']==hashlib.sha256(json.dumps(old+proof,sort_keys=True,ensure_ascii=False).encode()).hexdigest();assert len(http)==78
    Prior.setUpClass();s=Prior.s;rows=[]
    try:
        for c,r in zip(old+full,http):
            assert c['id']==r['id'] and r['shadow']['raw_sha256']==raw_id(c['raw']) and r['expected']==gold(c)
            # replay gate pre-baseline without looking at the baseline response
            before=s.inspect(c['raw']);v,why=authorize(c['raw'],before,s.binding)
            scored=compare(c,dict(before,candidate=v),r['response'],canonical,gold)
            rows.append(dict(id=c['id'],suite='legacy54' if c in old else 'source_led24',expected=gold(c),eligible=v,reason=why,proof=before,baseline_correct=scored['baseline_correct'],counterfactual_correct=scored['counterfactual_correct'],rescue=scored['rescue'],regression=scored['regression']))
        for c in proof:
            p=s.inspect(c['raw']);v,why=authorize(c['raw'],p,s.binding);g=gold(c)
            rows.append(dict(id=c['id'],suite='proof362',expected=g,eligible=v,reason=why,proof=p,proof_correct=p['candidate']==g and (g is None or set(c['records'])<=set(p['proof_ids']))))
        for suite,cases in [('development16',DEV),('adversarial12',[(q,None) for q in BAD]),('dev33_source26',CASES),('dev33_free12',FREE),('dev33_bad20',[(q,None) for q in BAD33])]:
            for i,(q,g) in enumerate(cases):
                p=s.inspect(q);v,why=authorize(q,p,s.binding);rows.append(dict(id=f'{suite}-{i+1:02}',suite=suite,expected=g,eligible=v,reason=why,proof=p))
    finally:Prior.tearDownClass()
    def stats(rs):
        served=[x for x in rs if x['eligible'] is not None];return dict(n=len(rs),eligible=len(served),correct=sum(x['eligible']==x['expected'] for x in served),wrong=[x['id'] for x in served if x['eligible']!=x['expected']],reason_counts=dict(collections.Counter(x['reason'] for x in rs)),baseline_correct=sum(x.get('baseline_correct',False) for x in rs) if 'baseline_correct' in rs[0] else None,counterfactual_correct=sum(x.get('counterfactual_correct',False) for x in rs) if 'counterfactual_correct' in rs[0] else None,rescues=[x['id'] for x in rs if x.get('rescue')],regressions=[x['id'] for x in rs if x.get('regression')],p50_proof_ms=statistics.median(x['proof']['latency_ms'] for x in rs))
    groups={k:stats([r for r in rows if r['suite']==k]) for k in sorted({r['suite'] for r in rows})}
    summary={'scope':'CPU replay using synthetic runtime binding + stored prior HTTP; same-author source-led development, NOT independent; actual native parser trial not executed','groups':groups,'proof_regression':sum(r.get('proof_correct',False) for r in rows if r['suite']=='proof362'),'release_promotion':False,'fresh_holdout_used':False,'neural_calls':0}
    summary['pass']=summary['proof_regression']==362 and all(not g['wrong'] and not g['regressions'] for g in groups.values()) and groups['legacy54']['eligible']>0 and groups['development16']['eligible']>0
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));(out/'rows.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));print(json.dumps(summary,ensure_ascii=False,indent=2));return summary['pass']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.prior,a.out) else 2)
