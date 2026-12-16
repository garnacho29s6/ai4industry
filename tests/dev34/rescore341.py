"""Offline audit of DEV3.4.1 report; original archive unchanged."""
import sys,json,hashlib,statistics,zipfile,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tools'):sys.path.insert(0,str(ROOT/p))
from cases30 import build,gold,canonical
from cases34 import build_dev,BAD
from sample_parser import split_sample
from dev30_shadow.integration import raw_id
from run_dev34_gpu import display_canonical,compare

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def median(xs):return statistics.median(xs) if xs else None

def main():
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(a.report) as z:
        assert z.testzip() is None
        load=lambda n:json.loads(z.read(n))
        protocol=load('protocol.json');orig=load('summary.json');status=load('final_status.json');adversarial=load('adversarial.json');http=[json.loads(l) for l in z.read('http.jsonl').splitlines()];proof=[json.loads(l) for l in z.read('proofs.jsonl').splitlines()]
    old,probes,full=build();dev=build_dev();cs=old+full+dev
    assert protocol['source_sha256']=='526bf241e6cc758eb5af51734e97cbbe9fe7eee9cf8ae1960c7c68ef86718cdd'
    assert protocol['case_digest']==digest(old+probes) and protocol['development_digest']==digest(dev+BAD) and protocol['fresh_holdout_used'] is False
    assert len(cs)==len(http)==94 and len(probes)==len(proof)==362 and len(adversarial)==len(BAD)==12
    assert len(set(r['id'] for r in http))==94 and len(set(r['id'] for r in proof))==362
    changes=[];rr=[];pp=[]
    for r,c in zip(http,cs):
        assert r['id']==c['id'] and r['gate']['raw_sha256']==raw_id(c['raw'])
        g=gold(c);assert g is not None
        # Only these two non-null compact keys were misread by the original host scorer.
        assert r['expected']==g or (r['id'] in ('dev34-07','dev34-08') and r['expected'] is None)
        (_,kind),_,opts=split_sample(c['raw'])
        def pred(x):
            v=canonical(x.get('canonical_answer'),kind,opts)
            return v if x.get('valid') is True and v is not None and display_canonical(x.get('answer'),kind,opts,canonical)==v else None
        pv,bv=pred(r['response']),pred(r['baseline_response']);assert pv==r['trial_prediction'] and bv==r['baseline_prediction']
        if r['gate']['served']:
            assert r['response']['route']=='DEV34_TEXT' and r['gate']['candidate']==pv and r['gate']['proof']['raw_sha256']==raw_id(c['raw'])
        else:assert r['response']==r['baseline_response'] and r['response']['route']!='DEV34_TEXT'
        x=dict(r,expected=g,baseline_correct=bv==g,trial_correct=pv==g,rescue=pv==g and bv!=g,regression=bv==g and pv!=g);rr.append(x)
        if any(r[k]!=x[k] for k in ('expected','baseline_correct','trial_correct','rescue','regression')):changes.append({k:x[k] for k in ('id','expected','trial_prediction','baseline_prediction','trial_correct','baseline_correct','rescue','regression')})
    for r,c in zip(proof,probes):
        s=r['shadow'];assert r['id']==c['id'] and r['expected']==gold(c) and s['raw_sha256']==raw_id(c['raw']) and s['automatic_answer_allowed'] is False and s['model_calls']==0
        x=compare(c,s,None,canonical,gold);x.update(gate_candidate=r['gate_candidate'],gate_reason=r['gate_reason']);assert x['proof_correct']==r['proof_correct'];pp.append(x)
    def stats(rows):
        served=[r for r in rows if r['gate']['served']]
        return {'n':len(rows),'baseline_correct':sum(r['baseline_correct'] for r in rows),'trial_correct':sum(r['trial_correct'] for r in rows),'served':len(served),'wrong_served':[r['id'] for r in served if not r['trial_correct']],'rescues':[r['id'] for r in rows if r['rescue']],'regressions':[r['id'] for r in rows if r['regression']],'accepted_trial_http_p50_ms':median([r['http_ms'] for r in served]),'accepted_paired_baseline_http_p50_ms':median([r['paired_baseline_ms'] for r in served]),'fallback_gate_p50_ms':median([r['gate']['gate_ms'] for r in rows if not r['gate']['served']]),'fallback_n':len(rows)-len(served),'remaining_wrong':[r['id'] for r in rows if not r['trial_correct']]}
    groups={k:stats([r for r in rr if r['suite']==k]) for k in ('legacy54','source_led24','development16')}
    wrong=[r['id'] for r in pp if not r['proof_correct'] or (r['gate_candidate'] is not None and r['gate_candidate']!=r['expected'])];bad=[r['id'] for r in adversarial if r['gate_candidate'] is not None]
    gate=len(rr)==94 and len(pp)==362 and not wrong and not bad and not status['circuit_open'] and groups['legacy54']['trial_correct']==54 and groups['legacy54']['served']>0 and groups['development16']['served']>0 and all(not x['wrong_served'] and not x['regressions'] for x in groups.values())
    summary=dict(orig,groups=groups,all_http94=stats(rr),proof_only={'n':len(pp),'wrong':wrong,'eligible':sum(r['gate_candidate'] is not None for r in pp)},adversarial_wrong=bad,gate_pass=gate,original_gate_pass=orig['gate_pass'],input_archive_sha256=hashlib.sha256(a.report.read_bytes()).hexdigest(),changes=changes,scope='Offline QA gold normalization only; actual saved runtime responses; no new GPU inference, holdout or production promotion')
    for n,rows in [('http_rescored.jsonl',rr),('proofs_rescored.jsonl',pp)]: (a.out/n).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    (a.out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2));return 0 if gate else 2
if __name__=='__main__':raise SystemExit(main())
