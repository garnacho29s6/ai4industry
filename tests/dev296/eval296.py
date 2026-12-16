import argparse,json,hashlib,statistics,time
from pathlib import Path
from collections import Counter
from audit296 import audit
from manual_review296 import review
from global296 import catalogue,Index,metrics,fingerprint
from fullbook.compiler.universal_reasoner import Engine
from ontology295 import Catalogue
from generalized295 import evaluate
from eval295 import sweep_cases,evaluate_set,read_challenge
from replay import read_cases
ROOT=Path(__file__).resolve().parent
PROBE_SHA='2c5083e9df96d11024eded46fae5442668dffa91be199f7a2a8b72c3fee13bcd'
def dump(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def probes():
    p=ROOT/'probes.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==PROBE_SHA;return json.loads(p.read_bytes())
def run(out):
    out.mkdir(parents=True,exist_ok=True);rows,journal,old,inv,kb,binding=audit();cat=Catalogue(kb);E=Engine(kb);f=lambda q:evaluate(q,binding,E,cat)
    manual=review();dump(out/'manual_review_journal.json',manual);dump(out/'knowledge_audit.json',rows);dump(out/'repair_journal.json',journal);dump(out/'inventory_repaired.json',inv)
    # Prior rejected typed facts, and entire facts work queue, independently of retrieval probes.
    dump(out/'fact_review_queue.json',[r for r in rows if r['kind']=='facts' and not r['offline_group_ready']]);dump(out/'typed_source_review_queue.json',[r for r in rows if r['kind']=='facts' and r['typed_quantity'] and not r['existing_source_gate']])
    results={k:evaluate_set(c,f,out/(k+'.jsonl')) for k,c in [('historical58',read_cases()),('challenge48',read_challenge()),('repaired_sweep',sweep_cases(E,inv))]}
    cards=catalogue(rows);dump(out/'catalogue.json',cards);idx=Index(cards);pp=probes();assert all(set(p['gold'])<=idx.by.keys() for p in pp);rank={};graph={};lat=[]
    for p in pp:
        t=time.perf_counter();r=idx.lexical(p['query']);rank[p['id']]=r;graph[p['id']]=idx.expand(r[:20],r);lat.append((time.perf_counter()-t)*1000)
    dump(out/'lexical_rankings.json',rank);dump(out/'graph_rankings.json',graph)
    summary={'scope':'source-only audit, source-led retrieval probes; no independent review or holdout, no runtime binding','audit_counts':dict(Counter(r['kind'] for r in rows)),'fact_tiers':dict(Counter(r['tier'] for r in rows if r['kind']=='facts')),'all_tiers':dict(Counter(r['tier'] for r in rows)),'repairs':len(journal),'manual_review_records':len(manual),'manual_review_previously_blocked_typed':sum(r['id'] in {m['id'] for m in manual} for r in rows if r['kind']=='facts' and r['typed_quantity'] and not r['existing_source_gate']),'before':{k:old[k] for k in ('typed_records','eligible_typed_records','ready_groups','ready_records')},'after':{k:inv[k] for k in ('typed_records','eligible_typed_records','ready_groups','ready_records')},'planner':results,'catalogue_counts':dict(Counter(r['kind'] for r in cards)),'catalogue_sha256':fingerprint(cards),'probe_sha256':PROBE_SHA,'lexical':metrics(pp,rank),'lexical_graph':metrics(pp,graph),'lexical_graph_p50_ms':statistics.median(lat),'neural_gpu_run':False,'release_promotion':False,'automatic_answer_authorizations':sum(r['automatic_answer_allowed'] for r in cards)}
    summary['cpu_gate']=all(sum(g['correct'] for g in x['groups'].values())==x['count'] and not any(x[k] for k in ('wrong_candidates','wrong_links','wrong_evidence','errors')) for x in results.values()) and len(journal)==3 and summary['automatic_answer_authorizations']==0
    dump(out/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2));return summary
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();raise SystemExit(0 if run(a.out)['cpu_gate'] else 2)
