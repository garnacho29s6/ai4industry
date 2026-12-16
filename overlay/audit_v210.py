"""Regression-only audit; only after source KB frozen. No gold in solver inputs."""
import sys,json,zipfile,collections
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
from knowledge_engine import candidate as baseline
from calc_v210 import candidate
from v210_overlay import direct_eligible
from ai4industry.policy import route,needs_vision
src,out=map(Path,sys.argv[1:3]);rows=[]
with zipfile.ZipFile(src) as z:
 for item in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(item['raw']);old=baseline(q);new=candidate(q) if old['status']=='unsupported' else {'status':'not_called'}
  rows.append({'id':item['id'],'old':old,'extension':new,'direct_eligible':direct_eligible(q,route(q),needs_vision(q)),'wide_direct_eligible':direct_eligible(q,route(q),needs_vision(q),wide=True)})
 gold={q['id']:q for q in json.loads(z.read('questions.json'))}
assert set(gold)=={r['id'] for r in rows}
for r in rows:
 g=gold[r['id']];c=r['old'] if r['old']['status']=='solved' else r['extension'];r['correct']=is_correct(parse(c['answer'],g),g) if c['status']=='solved' else None
report={'n':len(rows),'legacy_hits':sum(r['old']['status']=='solved' for r in rows),'extension_hits':sum(r['extension']['status']=='solved' for r in rows),'combined_correct':sum(r['correct'] is True for r in rows),'combined_wrong':sum(r['correct'] is False for r in rows),'direct_eligible':sum(r['direct_eligible'] for r in rows),'wide_direct_eligible':sum(r['wide_direct_eligible'] for r in rows),'rows':rows}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print({k:v for k,v in report.items() if k!='rows'});assert not report['combined_wrong'],'CPU gate failed'
