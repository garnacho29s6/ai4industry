"""Local integration diagnostics. No actual FTReady weights or model inference."""
import argparse,hashlib,json,tempfile,statistics
from pathlib import Path
from cases30 import build,gold
from fullbook.bridge import blocks,runtime_binding
from dev30_shadow.integration import RuntimeShadow

def run(out):
    out.mkdir(parents=True,exist_ok=True);old,proof,full=build()
    with tempfile.TemporaryDirectory() as td:
        rt=Path(td);p=rt/'D1_draft/blocks.jsonl';p.parent.mkdir();p.write_text(''.join(json.dumps(dict(b,id=i),ensure_ascii=False)+'\n' for i,b in blocks().items()));(rt/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}))
        bind=runtime_binding(str(rt));s=RuntimeShadow(bind)
        result={}
        for label,cases in [('legacy54',old),('proof_only',proof),('source_led24',full)]:
            rr=[]
            for c in cases:
                r=s.inspect(c['raw']);g=gold(c);valid=r['candidate']==g and (r['candidate'] is None or set(c.get('records',[]))<=set(r['proof_ids']));rr.append({'id':c['id'],'suite':c.get('suite',label),'expected':g,'proof_correct':valid,'wrong_candidate':r['candidate'] is not None and not valid,'shadow':r})
            with (out/(label+'.jsonl')).open('w') as f:
                for row in rr:f.write(json.dumps(row,ensure_ascii=False)+'\n')
            result[label]={'n':len(rr),'expected_abstentions':sum(x['expected'] is None for x in rr),'correct_candidates':sum(x['proof_correct'] and x['shadow']['candidate'] is not None for x in rr),'correct_abstentions':sum(x['proof_correct'] and x['shadow']['candidate'] is None for x in rr),'wrong_candidates':sum(x['wrong_candidate'] for x in rr),'unresolved_navigation':sum(x['shadow']['route']=='unresolved_navigation' for x in rr),'p50_ms':statistics.median(x['shadow']['latency_ms'] for x in rr),'p95_ms':sorted(x['shadow']['latency_ms'] for x in rr)[int(.95*(len(rr)-1))]}
        summary={'scope':'CPU local synthetic manifest using matching source blocks; not real FTReady or GPU; no actual baseline answers; no independent holdout','synthetic_binding':s.info,'results':result,'automatic_answer_authorizations':0,'model_calls':0,'release_promotion':False,'pass':result['proof_only']['correct_candidates']==318 and result['proof_only']['correct_abstentions']==44 and not any(x['wrong_candidates'] for x in result.values())}
        (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));return summary['pass']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);raise SystemExit(0 if run(p.parse_args().out) else 2)
