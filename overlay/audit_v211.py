"""Post-freeze regression audit. No benchmark/gold used in constructing or routing formulas."""
import sys,json,zipfile,hashlib,time,statistics
from pathlib import Path
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
import knowledge_engine as k,calc_v210 as old,calc_v211 as new
from v211_overlay import combine
src,out=map(Path,sys.argv[1:3]);rows=[]
def baseline(q,**kw):
 r=k.candidate(q,**kw)
 return old.candidate(q) if r['status']=='unsupported' else r
with zipfile.ZipFile(src) as z:
 for item in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(item['raw']);r=baseline(q);t=time.perf_counter();x=combine(lambda *_a,**_kw:r,q,'v211_knowledge');elapsed=time.perf_counter()-t
  rows.append({'id':item['id'],'baseline':r,'candidate':x,'added':r['status']!='solved' and x['status']=='solved','incremental_seconds':elapsed})
 gold={q['id']:q for q in json.loads(z.read('questions.json'))}
assert set(gold)=={r['id'] for r in rows}
for r in rows:
 g=gold[r['id']];x=r['candidate'];r['correct']=is_correct(parse(x['answer'],g),g) if x['status']=='solved' else None
report={'n':len(rows),'source_sha256':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in ('calc_v211.py','advanced_formula_kb.json','v211_overlay.py')},'baseline_hits':sum(r['baseline']['status']=='solved' for r in rows),'new_hits':sum(r['added'] for r in rows),'combined_correct':sum(r['correct'] is True for r in rows),'combined_wrong':sum(r['correct'] is False for r in rows),'new_wrong':sum(r['added'] and r['correct'] is False for r in rows),'baseline_regressions':sum(r['baseline']['status']=='solved' and r['baseline']!=r['candidate'] for r in rows),'mean_incremental_seconds':statistics.mean(r['incremental_seconds'] for r in rows),'rows':rows}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print({k:v for k,v in report.items() if k!='rows'});assert not report['combined_wrong'] and not report['baseline_regressions'],'CPU gate failed'
