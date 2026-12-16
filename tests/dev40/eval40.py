"""CPU proof and saved-response replay, never represented as new GPU inference."""
import argparse,sys,json,statistics,time,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tests/dev34','tests/dev40','tools'):sys.path.insert(0,str(ROOT/p))
from cases40 import cases,http_cases,raw
from cases30 import build,gold
from cases34 import build_dev
from dev40_visual.planner import VisualPlanner,P
from dev40_visual.gate import VisualGate
from dev30_shadow.integration import raw_id
from sample_parser import split_sample

def stats(xs):return {'p50_ms':statistics.median(xs),'p95_ms':sorted(xs)[min(len(xs)-1,int(.95*len(xs)))],'max_ms':max(xs)}
def main(out,replay):
    out.mkdir(parents=True,exist_ok=True);m=json.loads((P/'review.json').read_text());p=VisualPlanner({'matched_assets':m['assets']});cs=cases();g=VisualGate(p,'trial',lambda raw,v:{'parser_policy':'mock_native'});rs=[]
    for c in cs:
        r=p.inspect(c['raw']);r['id']=c['id'];r['expected']=c['answer'];r['correct']=r['candidate']==r['expected'] and (r['candidate'] is None or set(c['records'])<=set(r['proof_ids']));rs.append(r)
    (out/'visual_proofs.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rs));assert all(r['correct'] for r in rs)
    mock=[];lat=[]
    for _ in range(5):
        for c in cs:
            if c['answer'] is None:continue
            r=g.run(c['raw'],lambda q:{'fallback':True});assert g.last['served'] and g.last['proof']['candidate']==c['answer'];lat.append(g.last['gate_ms']);mock.append(c['id'])
    for c in cs:
        if c['answer'] is None:
            assert g.run(c['raw'],lambda q:{'fallback':True})=={'fallback':True}
    old,proof,full=build();old+=full+build_dev();t=[];replayed=[]
    if replay:
        z=zipfile.ZipFile(replay);prior={r['id']:r for r in map(json.loads,z.read('http_rescored.jsonl').decode().splitlines())};assert set(prior)=={c['id'] for c in old}
        for c in old:
            rr=prior[c['id']];assert rr['gate']['raw_sha256']==raw_id(c['raw']) and gold(c)==rr['expected'];base=rr['response'];v=g.run(c['raw'],lambda q:base);assert v is base and not g.last['served'];t.append(g.last['gate_ms']);replayed.append({'id':c['id'],'same_response':True,'saved_correct':rr['trial_correct'],'visual_gate_ms':g.last['gate_ms']})
    (out/'text_replay.json').write_text(json.dumps(replayed,ensure_ascii=False,indent=2))
    summary={'scope':'CPU mock asset binding and native parser; existing GPU responses replayed; no new GPU, no independent holdout','visual_review':p.info,'positive':sum(c['answer'] is not None for c in cs),'abstain':sum(c['answer'] is None for c in cs),'all_correct':sum(r['correct'] for r in rs),'total':len(cs),'swaps':sum(c['answer'] is not None and split_sample(c['raw'])[0][1]!='true_false' for c in cs),'visual_http_planned':len(http_cases(cs)),'proof_p50_p95':stats([r['latency_ms'] for r in rs if r['candidate']]),'trial_mock_native_latency':stats(lat),'mock_trial_runs':len(mock),'text_replay_n':len(replayed),'text_replay_saved_correct':sum(r['saved_correct'] for r in replayed),'text_visual_gate_overhead':stats(t) if t else None,'new_model_parameters':0}
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--replay',type=Path);a=ap.parse_args();main(a.out,a.replay)
