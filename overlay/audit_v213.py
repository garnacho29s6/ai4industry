"""CPU regression + candidate counts. Gold used only after candidate selection."""
import sys,json,zipfile,io,statistics
from pathlib import Path
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
from ai4industry import policy
import knowledge_engine as k,calc_v210 as c0,calc_v211 as c1,calc_v212 as c2,calc_v213 as c3
import v212_overlay as p,v213_overlay as o
src,out=map(Path,sys.argv[1:3]);trace={}
if len(sys.argv)>3 and Path(sys.argv[3]).is_file():
 with zipfile.ZipFile(sys.argv[3]) as z,zipfile.ZipFile(io.BytesIO(z.read('ep2_v212_speed_original_examsim170.zip'))) as a:trace={r['id']:r for r in map(json.loads,a.read('predictions.jsonl').splitlines())}
rows=[]
with zipfile.ZipFile(src) as z:
 for item in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(item['raw']);r=k.candidate(q)
  for c in (c0,c1,c2):
   if r['status']=='unsupported':r=c.candidate(q)
  new=c3.candidate(q) if r['status']=='unsupported' else r
  t=trace.get(item['id'],{});visual=bool(policy.needs_vision(q) or t.get('image_assets') or t.get('explicit_assets'));route=policy.route(q)
  llm=new['status']!='solved';old_direct=llm and p.eligible(q,route,visual,True,True);direct=llm and o.direct_eligible(q,route,visual);short=llm and not direct and o.short_eligible(q,route,visual)
  rows.append({'id':item['id'],'before':r,'after':new,'direct_old':old_direct,'direct':direct,'short':short,'visual':visual,'baseline_seconds':t.get('seconds'),'baseline_output_tokens':t.get('output_tokens')})
 gold={r['id']:r for r in json.loads(z.read('questions.json'))}
assert set(gold)=={r['id'] for r in rows}
for r in rows:
 x=r['after'];q=gold[r['id']];r['correct']=is_correct(parse(x['answer'],q),q) if x['status']=='solved' else None
summary={'n':len(rows),'prior_hits':sum(r['before']['status']=='solved' for r in rows),'new_hits':sum(r['before']['status']!='solved' and r['after']['status']=='solved' for r in rows),'correct':sum(r['correct'] is True for r in rows),'wrong':sum(r['correct'] is False for r in rows),'regressions':sum(r['before']['status']=='solved' and r['before']!=r['after'] for r in rows),'direct_old':sum(r['direct_old'] for r in rows),'direct_candidates':sum(r['direct'] for r in rows),'short_candidates':sum(r['short'] for r in rows),'vision_trace_used':bool(trace)}
out.write_text(json.dumps({**summary,'rows':rows},ensure_ascii=False,indent=2));print(summary);assert not summary['wrong'] and not summary['regressions']
