"""Post-freeze CPU regression and router eligibility (not measured inference)."""
import sys,json,zipfile,time,statistics,hashlib,io
from pathlib import Path
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
from ai4industry import policy
import knowledge_engine as k,calc_v210 as c0,calc_v211 as c1,calc_v212 as c2
import v212_overlay as o
src,out=map(Path,sys.argv[1:3]);trace={}
if len(sys.argv)>3 and Path(sys.argv[3]).is_file():
 with zipfile.ZipFile(sys.argv[3]) as z,zipfile.ZipFile(io.BytesIO(z.read('ep2_v29_combined_original_examsim170.zip'))) as a:
  trace={r['id']:r for r in map(json.loads,a.read('predictions.jsonl').splitlines())}
rows=[]
with zipfile.ZipFile(src) as z:
 for item in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(item['raw']);r=k.candidate(q);old=r
  if old['status']=='unsupported':old=c0.candidate(q)
  if old['status']=='unsupported':old=c1.candidate(q)
  t=time.perf_counter();new=c2.candidate(q) if old['status']=='unsupported' else old;elapsed=time.perf_counter()-t
  v=trace.get(item['id'],{});visual=bool(policy.needs_vision(q) or v.get('image_assets') or v.get('explicit_assets'));route=policy.route(q)
  direct=old['status']!='solved' and new['status']!='solved' and o.eligible(q,route,visual,True)
  narrow=old['status']!='solved' and new['status']!='solved' and o.eligible(q,route,visual,False)
  text=old['status']!='solved' and new['status']!='solved' and o.eligible(q,route,visual,True,True)
  rows.append({'direct_text':text,'id':item['id'],'v29':r,'before':old,'after':new,'added':old['status']!='solved' and new['status']=='solved','direct_candidate':direct,'direct_narrow':narrow,'visual':visual,'elapsed':elapsed})
 gold={r['id']:r for r in json.loads(z.read('questions.json'))}
assert set(gold)=={r['id'] for r in rows}
for r in rows:
 x=r['after'];q=gold[r['id']];r['correct']=is_correct(parse(x['answer'],q),q) if x['status']=='solved' else None
summary={'n':len(rows),'baseline_hits':sum(r['v29']['status']=='solved' for r in rows),'prior_hits':sum(r['before']['status']=='solved' for r in rows),'new_hits':sum(r['added'] for r in rows),'combined_correct':sum(r['correct'] is True for r in rows),'combined_wrong':sum(r['correct'] is False for r in rows),'baseline_regressions':sum(r['before']['status']=='solved' and r['before']!=r['after'] for r in rows),'direct_candidates':sum(r['direct_candidate'] for r in rows),'direct_narrow':sum(r['direct_narrow'] for r in rows),'direct_text_candidates':sum(r['direct_text'] for r in rows),'vision_trace_used':bool(trace),'mean_incremental_seconds':statistics.mean(r['elapsed'] for r in rows),'source_sha256':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in o.FILES}}
out.write_text(json.dumps({**summary,'rows':rows},ensure_ascii=False,indent=2));print(summary);assert not summary['combined_wrong'] and not summary['baseline_regressions']
