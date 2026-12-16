"""CPU-only review, with isolated historical regression. No benchmark/holdout reads except existing development fixtures."""
import argparse,json,statistics,time,subprocess,os,sys
from pathlib import Path
from audit297 import review_inventory
from verified297 import VerifiedKnowledge
from test_dev297 import claim
from fullbook.bridge import blocks
from eval296 import run as prior_run
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent

def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def run(out):
    out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/x) for x in ('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tests/dev297','tools')),CUDA_VISIBLE_DEVICES='',PYTHONUNBUFFERED='1')
    # verify_source extracts and verifies the nested evidence archive files.
    for script,name in [(ROOT/'tools/verify_source.py','source.log'),(HERE/'test_dev297.py','contracts.log'),(ROOT/'tests/dev296/test_dev296.py','prior_contracts.log')]:
        p=subprocess.run([sys.executable,str(script)],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/name).write_text(p.stdout);print(p.stdout,end='',flush=True);p.check_returncode()
    v=VerifiedKnowledge();items,sidecar,summary=review_inventory(v);dump(out/'cross_bank_review.json',items);dump(out/'retrieval_proof_sidecar.json',sidecar);dump(out/'review_manifest.json',{'entries':v.entries});dump(out/'pending_facts.json',[i for i in items if i['kind']=='facts' and i['status']=='pending_review']);dump(out/'explicit_conflicts.json',[i for i in items if any('conflict' in f or 'collision' in f for f in i['structural_flags'])])
    binding={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()};rows=[];lat=[]
    for e in v.entries:
        c=claim(e);r=v.evaluate(c,binding);rows.append({'claim':c,'expected':'PASS','report':r});lat.append(r['latency_ms'])
    (out/'structured_proofs.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));summary['structured_sweep']={'count':len(rows),'pass':sum(r['report']['state']=='PASS' for r in rows),'p50_ms':statistics.median(lat),'max_ms':max(lat)}
    prior=prior_run(out/'prior_cpu');summary['prior_cpu_gate']=prior['cpu_gate'];summary['prior_planner']=prior['planner'];summary['catalogue_matches_prior']=prior['catalogue_sha256']==summary['catalogue_sha256_unchanged'];summary['gate_pass']=summary['structured_sweep']['pass']==len(rows) and prior['cpu_gate'] and summary['catalogue_matches_prior'] and summary['overlap']==0 and summary['automatic_answer_authorizations']==0
    dump(out/'summary.json',summary);print('DEV297 SUMMARY',json.dumps(summary,ensure_ascii=False));return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.out)['gate_pass'] else 2)
