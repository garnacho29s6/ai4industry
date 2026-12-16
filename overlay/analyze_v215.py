"""Post-inference report for direct-answer competition; no guessed match scoring."""
import json,zipfile,sys,statistics,math,io
from pathlib import Path
from collections import Counter,defaultdict
from ai4industry.scoring import parse,is_correct

def quantile(a,p):
    a=sorted(a);i=(len(a)-1)*p;l=int(i);h=math.ceil(i);return a[l]+(a[h]-a[l])*(i-l)
def metrics(rows):
    if not rows:return {'n':0}
    x=[r['latency'] for r in rows];return {'n':len(x),'correct':sum(r['correct'] for r in rows),'accuracy':sum(r['correct'] for r in rows)/len(x),'mean':statistics.mean(x),'p50':quantile(x,.5),'p95':quantile(x,.95),'p99':quantile(x,.99),'max':max(x),'under_2s':sum(t<=2 for t in x),'under_3s':sum(t<=3 for t in x),'over_7s':sum(t>7 for t in x),'over_90s_model_only':sum(t>90 for t in x),'mean_output_tokens':statistics.mean(r['tokens'] for r in rows)}
def pair(path,rows,proto,gold):
    if not path.is_file():return {'status':'not_available'}
    with zipfile.ZipFile(path) as z:
        names=[x for x in z.namelist() if x.endswith('_original_examsim170.zip')]
        if len(names)!=1:return {'status':'ambiguous_baseline'}
        with zipfile.ZipFile(io.BytesIO(z.read(names[0]))) as zz:
            oldp=json.loads(zz.read('protocol.json'));old={r['id']:r for r in map(json.loads,zz.read('predictions.jsonl').splitlines())}
    keys=('input_hash','tii_mode','tii_weights_sha256','precision','vision_resolution','release_manifest_sha256','model_snapshot_hashes','index_hashes','code_hashes')
    mismatch=[k for k in keys if oldp.get(k)!=proto.get(k)]
    if oldp.get('environment',{}).get('adapter_sha256')!=proto.get('environment',{}).get('adapter_sha256'):mismatch.append('adapter_sha256')
    if mismatch or set(old)!=set(gold):return {'status':'not_comparable','mismatched':mismatch}
    changes=[]
    for r in rows:
        g=gold[r['id']];a=old[r['id']];ok=is_correct(parse(a['answer'],g),g)
        if ok!=r['correct']:changes.append({'id':r['id'],'before_correct':ok,'after_correct':r['correct'],'before':a['answer'],'after':r['answer']})
    return {'status':'compared','same_gpu':oldp.get('gpu')==proto.get('gpu'),'same_environment':oldp.get('environment')==proto.get('environment'),'before_mean_raw_seconds':statistics.mean(x.get('raw_input_seconds',x['seconds']) for x in old.values()),'after_mean_raw_seconds':statistics.mean(r['latency'] for r in rows),'changes':changes,'correct_to_wrong':sum(x['before_correct'] for x in changes),'wrong_to_correct':sum(x['after_correct'] for x in changes)}

def main():
    run,bench,out=map(Path,sys.argv[1:4]);proto=json.loads((run/'protocol.json').read_text());pred=list(map(json.loads,(run/'predictions.jsonl').read_text().splitlines()))
    with zipfile.ZipFile(bench) as z:gold={q['id']:q for q in json.loads(z.read('questions.json'))}
    assert len(pred)==len(gold) and {r['id'] for r in pred}==set(gold)
    rows=[];groups=defaultdict(list);profiles=[]
    for r in pred:
        g=gold[r['id']];attempts=r.get('attempts',[]);flags=[a.get('v213',a.get('v212',{})) for a in attempts]
        route='fast_path' if r.get('vision_policy')=='v29_fast_path' else 'vision' if r.get('visual_tokens',0) else 'direct' if any(f.get('direct') for f in flags) else 'short' if any(f.get('short') for f in flags) else r.get('route','unknown')
        x={'id':r['id'],'answer':r['answer'],'correct':is_correct(parse(r['answer'],g),g),'valid':bool(r.get('valid')),'latency':r.get('raw_input_seconds',r['seconds']),'model_seconds':r['seconds'],'generation_seconds':r.get('generation_seconds',0),'tokens':r.get('output_tokens',0),'route':route,'group':g.get('group'),'type':g['question_type'],'internal_retry':any(f.get('retry') for f in flags),'explicit_conflict':any(a.get('v215',{}).get('explicit_conflict') for a in attempts),'deadline_exceeded':bool(r.get('deadline_exceeded'))}
        rows.append(x);groups['route:'+route].append(x);groups['type:'+x['type']].append(x)
        if x['group']:groups['group:'+x['group']].append(x)
        profiles.extend(p for a in attempts for p in a.get('v213_profile',[]))
    result={'overall':metrics(rows),'groups':{k:metrics(v) for k,v in groups.items()},'official_sample':[x for x in rows if x['group']=='official10'],'slowest_15':sorted(rows,key=lambda x:-x['latency'])[:15],'wrong':[x for x in rows if not x['correct']],'internal_retry_count':sum(x['internal_retry'] for x in rows),'invalid':sum(not x['valid'] for x in rows),'deadline_exceeded':sum(x['deadline_exceeded'] for x in rows),'explicit_conflicts':sum(x['explicit_conflict'] for x in rows),'profile':{'n':len(profiles),'medians':{k:statistics.median([p[k] for p in profiles if p.get(k) is not None]) if any(p.get(k) is not None for p in profiles) else None for k in ('ttft_seconds','decode_seconds','decode_tokens_per_second')}},'note':'raw input received to answer only. Excludes human typing/capture/hand raising. No guaranteed L40S speed or match scoring.'}
    if 'group:official10' in groups:
        result['paired']={Path(p).name:pair(Path(p),rows,proto,gold) for p in sys.argv[4:]}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result['overall'],indent=2),flush=True)
if __name__=='__main__':main()
