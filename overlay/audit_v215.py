"""Development-only deterministic solver and routing audit (never imports gold before inference)."""
import json,sys,zipfile,time,statistics
from pathlib import Path
from collections import Counter
from ai4industry.competition import parse_raw
from ai4industry.scoring import parse,is_correct
from ai4industry.policy import route,needs_vision
import v215_overlay as overlay
import v29_overlay as base
import v213_overlay as gen
src,out,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
overlay.install(mode);rows=[]
with zipfile.ZipFile(src) as z:
    raw=json.loads(z.read('inference_input.json'))
    for item in raw:
        q,_=parse_raw(item['raw']);t=time.perf_counter();r=base.candidate(q,formula=True,facts=True,rules=True);ms=(time.perf_counter()-t)*1000
        cond=route(q);visual=needs_vision(q)
        direct=mode!='v215_accuracy' and gen.direct_eligible(q,cond,visual)
        short=mode!='v215_accuracy' and not direct and gen.short_eligible(q,cond,visual)
        rows.append({'id':item['id'],'route':cond,'question_type':q['question_type'],'vision_policy_hint':visual,'solver':r,'solver_ms':ms,'direct_candidate':bool(r['status']!='solved' and direct),'short_candidate':bool(r['status']!='solved' and short)})
    gold={r['id']:r for r in json.loads(z.read('questions.json'))}
for r in rows:
    s=r['solver'];g=gold[r['id']];r['correct']=is_correct(parse(s['answer'],g),g) if s['status']=='solved' else None
summary={'mode':mode,'n':len(rows),'fast_path_hits':sum(r['solver']['status']=='solved' for r in rows),'fast_path_correct':sum(r['correct'] is True for r in rows),'fast_path_wrong':sum(r['correct'] is False for r in rows),'direct_candidates':sum(r['direct_candidate'] for r in rows),'short_candidates':sum(r['short_candidate'] for r in rows),'direct_by_type':dict(Counter(r['question_type'] for r in rows if r['direct_candidate'])),'short_by_type':dict(Counter(r['question_type'] for r in rows if r['short_candidate'])),'solver_mean_ms':statistics.mean(r['solver_ms'] for r in rows),'note':'Development CPU routing hint only. Retrieved images may change live routes. No LLM predictions, no holdout.'}
out.write_text(json.dumps({'summary':summary,'rows':rows},ensure_ascii=False,indent=2));print(summary,flush=True);assert summary['fast_path_wrong']==0
