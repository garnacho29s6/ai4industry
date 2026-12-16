"""Development-only CPU diagnostic. Gold is read only after candidate predictions."""
import sys,zipfile,json,collections
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from knowledge_engine import candidate
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
src,out=map(Path,sys.argv[1:3]);mode=sys.argv[3] if len(sys.argv)>3 else 'v29_combined';records=[]
assert mode in ('v29_shadow','v29_formula','v29_fact','v29_rule','v29_combined','v29_combined_vision')
with zipfile.ZipFile(src) as z:
 for r in json.loads(z.read('inference_input.json')):
  q,_=parse_raw(r['raw']);c=candidate(q,formula=mode not in ('v29_fact','v29_rule'),facts=mode not in ('v29_formula','v29_rule'),rules=mode not in ('v29_formula','v29_fact'))
  if c['status']=='solved' and parse(c['answer'],q) is None:c={**c,'status':'invalid_canonical'}
  records.append({'id':r['id'],'candidate':c})
 gold={q['id']:q for q in json.loads(z.read('questions.json'))}
assert set(gold)=={r['id'] for r in records}
for r in records:
 c=r['candidate'];r['correct']=is_correct(parse(c['answer'],gold[r['id']]),gold[r['id']]) if c['status']=='solved' else None
stats=collections.Counter(r['candidate']['status'] for r in records)
report={'mode':mode,'n':len(records),'statuses':dict(stats),'hits_correct':sum(r['correct'] is True for r in records),'hits_wrong':sum(r['correct'] is False for r in records),'rows':records}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print({k:v for k,v in report.items() if k!='rows'},flush=True)
# Never selectively disable individual questions. Reject the entire active variant if unsafe.
if mode!='v29_shadow':assert not report['hits_wrong'] and not stats['invalid_canonical'],'CPU candidate regression; use shadow or fix variant before GPU run.'
