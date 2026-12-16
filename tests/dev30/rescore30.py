"""Offline re-score, no GPU, no modification of the original archive. Run from patched source."""
import argparse,hashlib,json,zipfile,statistics
from pathlib import Path
from cases30 import build,gold,canonical
from run_dev30_gpu import compare
from dev30_shadow.integration import raw_id

def main():
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(a.report) as z:
        protocol=json.loads(z.read('protocol.json'));orig=json.loads(z.read('summary.json'));http=[json.loads(l) for l in z.read('http.jsonl').splitlines()];proof=[json.loads(l) for l in z.read('proofs.jsonl').splitlines()]
    cases,probes,full=build();digest=hashlib.sha256(json.dumps(cases+probes,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    assert protocol['case_digest']==digest and protocol['fresh_holdout_used'] is False
    def validate(rows,cs,baseline):
        assert len(rows)==len(cs) and len(set(r['id'] for r in rows))==len(cs)
        out=[]
        for r,c in zip(rows,cs):
            assert r['id']==c['id'] and r['expected']==gold(c) and r['shadow']['raw_sha256']==raw_id(c['raw'])
            assert r['shadow']['automatic_answer_allowed'] is False and r['shadow']['model_calls']==0 and r['shadow']['baseline_unchanged'] is True
            new=compare(c,r['shadow'],r['response'] if baseline else None,canonical,gold)
            if baseline:new['http_ms']=r['http_ms']
            out.append(new)
        return out
    rr=validate(http,cases+full,True);pp=validate(proof,probes,False)
    def stats(rs):
        return dict(n=len(rs),baseline_valid=sum(r['baseline_valid'] for r in rs),baseline_correct=sum(r['baseline_correct'] for r in rs),shadow_candidates=sum(r['candidate'] is not None for r in rs),counterfactual_correct=sum(r['counterfactual_correct'] for r in rs),rescues=[r['id'] for r in rs if r['rescue']],regressions=[r['id'] for r in rs if r['regression']],agreements=sum(r['candidate'] is not None and r['baseline_valid'] and r['candidate']==r['baseline_prediction'] for r in rs),http_p50_ms=statistics.median(r['http_ms'] for r in rs),shadow_p50_ms=statistics.median(r['shadow']['latency_ms'] for r in rs))
    wrong=[r['id'] for r in pp+rr if r['wrong_candidate']];legacy=[r for r in rr if r['suite']=='legacy54'];new=[r for r in rr if r['suite']!='legacy54']
    gate=len(legacy)==54 and all(r['baseline_correct'] for r in legacy) and all(r['proof_correct'] for r in pp) and not wrong and len(rr)==78
    changes=[{'id':old['id'],'suite':old['suite'],'old_valid':old['baseline_valid'],'new_valid':now['baseline_valid'],'old_correct':old['baseline_correct'],'new_correct':now['baseline_correct'],'expected':now['expected'],'prediction':now['baseline_prediction'],'answer':now['response']['answer'],'canonical_answer':now['response']['canonical_answer']} for old,now in zip(http,rr) if old['baseline_valid']!=now['baseline_valid'] or old['baseline_correct']!=now['baseline_correct']]
    summary={'scope':'offline correction of display-answer scoring only; original GPU run preserved; no new inference, independent holdout or release promotion','input_archive_sha256':hashlib.sha256(a.report.read_bytes()).hexdigest(),'original_source_sha256':protocol['source_sha256'],'case_digest':digest,'original_gate_pass':orig['gate_pass'],'rescored_gate_pass':gate,'all_requested_stages_complete':orig['all_requested_stages_complete'],'legacy54':stats(legacy),'source_led24':stats(new),'all_http78':stats(rr),'proof_only':{'n':len(pp),'correct':sum(r['proof_correct'] for r in pp),'accepted':sum(r['candidate'] is not None for r in pp)},'wrong_candidates':wrong,'changes':changes,'release_promotion':False}
    for n,rows in [('http_rescored.jsonl',rr),('proofs_rescored.jsonl',pp)]:
        (a.out/n).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    (a.out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2))
    return 0 if gate else 2
if __name__=='__main__':raise SystemExit(main())
