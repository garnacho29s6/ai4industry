import json,zipfile,sys,time,statistics
from pathlib import Path
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
import knowledge_engine as k,calc_v210 as c0,calc_v211 as c1,calc_v212 as c2,calc_v213 as c3,v214_overlay as prev,v214_review_overlay as new
src,out=map(Path,sys.argv[1:3]);rows=[]
with zipfile.ZipFile(src) as z:
 for item in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(item['raw']);r=k.candidate(q)
  for c in (c0,c1,c2):
   if r['status']=='unsupported':r=c.candidate(q)
  a=r;b=c3.candidate(q) if r['status']=='unsupported' else r
  prior={tag:prev.expansion(q) if old['status']=='unsupported' else old for tag,old in [('knowledge',a),('speed',b)]}
  t=time.perf_counter();extra=new.review.candidate(q) if any(v['status']=='unsupported' for v in prior.values()) else {'status':'not_run'};ms=(time.perf_counter()-t)*1000
  rows.append({'id':item['id'],'prior':prior,'extra':extra,'new':{tag:extra if old['status']=='unsupported' else old for tag,old in prior.items()},'extra_ms':ms})
 gold={r['id']:r for r in json.loads(z.read('questions.json'))}
summary={}
for tag in ('knowledge','speed'):
 for r in rows:
  v=r['new'][tag];q=gold[r['id']];r['correct_'+tag]=is_correct(parse(v['answer'],q),q) if v['status']=='solved' else None
 summary[tag]={'old_hits':sum(r['prior'][tag]['status']=='solved' for r in rows),'new_hits':sum(r['new'][tag]['status']=='solved' for r in rows),'correct':sum(r['correct_'+tag] is True for r in rows),'wrong':sum(r['correct_'+tag] is False for r in rows),'regressions':sum(r['prior'][tag]['status']=='solved' and r['prior'][tag]!=r['new'][tag] for r in rows)}
summary['n']=len(rows);summary['mean_extra_ms']=statistics.mean(r['extra_ms'] for r in rows if r['extra']['status']!='not_run');out.write_text(json.dumps({'summary':summary,'rows':rows},ensure_ascii=False,indent=2));print(summary);assert all(not summary[t]['wrong'] and not summary[t]['regressions'] for t in ('knowledge','speed'))
