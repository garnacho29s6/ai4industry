'''Candidate-only regression. Never pass gold to any candidate; no final holdout diagnostics.'''
import sys,json,zipfile,time,statistics
from pathlib import Path
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
import knowledge_engine as k,calc_v210 as c0,calc_v211 as c1,calc_v212 as c2,calc_v213 as c3,v214_overlay as o
src,out=map(Path,sys.argv[1:3]);rows=[]
with zipfile.ZipFile(src) as z:
 for item in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(item['raw']);r=k.candidate(q)
  for c in (c0,c1,c2):
   if r['status']=='unsupported':r=c.candidate(q)
  old212=r;old213=c3.candidate(q) if r['status']=='unsupported' else r
  t=time.perf_counter();x=o.expansion(q) if old212['status']=='unsupported' or old213['status']=='unsupported' else {'status':'not_run'};elapsed=time.perf_counter()-t
  rows.append({'id':item['id'],'old212':old212,'old213':old213,'expansion':x,'new212':x if old212['status']=='unsupported' else old212,'new213':x if old213['status']=='unsupported' else old213,'expansion_ms':elapsed*1000})
 gold={r['id']:r for r in json.loads(z.read('questions.json'))}
assert set(gold)=={r['id'] for r in rows}
summary={}
for suffix in ['212','213']:
 old='old'+suffix;new='new'+suffix
 for r in rows:
  x=r[new];q=gold[r['id']];r['correct'+suffix]=is_correct(parse(x['answer'],q),q) if x['status']=='solved' else None
 summary[suffix]={'prior_hits':sum(r[old]['status']=='solved' for r in rows),'new_hits':sum(r[old]['status']!='solved' and r[new]['status']=='solved' for r in rows),'correct':sum(r['correct'+suffix] is True for r in rows),'wrong':sum(r['correct'+suffix] is False for r in rows),'regressions':sum(r[old]['status']=='solved' and r[old]!=r[new] for r in rows)}
summary['mean_expansion_ms']=statistics.mean(r['expansion_ms'] for r in rows if r['expansion']['status']!='not_run');summary['n']=len(rows)
out.write_text(json.dumps({'summary':summary,'rows':rows},ensure_ascii=False,indent=2));print(summary);assert all(not summary[s]['wrong'] and not summary[s]['regressions'] for s in ['212','213'])
