"""Compare measured results, not a release gate for unseen data."""
import sys,json,zipfile,io,statistics
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from ai4industry.scoring import parse,is_correct
base,run,bench,out=map(Path,sys.argv[1:5])
with zipfile.ZipFile(base) as z,zipfile.ZipFile(io.BytesIO(z.read('ep2_v29_combined_original_examsim170.zip'))) as b:
 bp=json.loads(b.read('protocol.json'));old={r['id']:r for r in map(json.loads,b.read('predictions.jsonl').splitlines())}
np=json.loads((run/'protocol.json').read_text());new={r['id']:r for r in map(json.loads,(run/'predictions.jsonl').read_text().splitlines())}
with zipfile.ZipFile(bench) as z:gold={q['id']:q for q in json.loads(z.read('questions.json'))}
keys=('input_hash','tii_mode','vision_resolution','precision','release_manifest_sha256','model_snapshot_hashes','index_hashes','code_hashes')
changed=[k for k in keys if bp.get(k)!=np.get(k)]
if changed:
 out.write_text(json.dumps({'status':'skipped_protocol_mismatch','keys':changed},indent=2));print('Comparison skipped',changed);sys.exit(0)
assert set(old)==set(new)==set(gold)
changes=[]
for i,g in gold.items():
 a=is_correct(parse(old[i]['answer'],g),g);b=is_correct(parse(new[i]['answer'],g),g)
 if a!=b:changes.append({'id':i,'before_correct':a,'after_correct':b,'before':old[i]['answer'],'after':new[i]['answer']})
result={'status':'compared','correct_to_wrong':sum(x['before_correct'] for x in changes),'wrong_to_correct':sum(x['after_correct'] for x in changes),'changes':changes,'same_gpu':bp.get('gpu')==np.get('gpu'),'before_gpu':bp.get('gpu'),'after_gpu':np.get('gpu'),'before_mean':statistics.mean(x['seconds'] for x in old.values()),'after_mean':statistics.mean(x['seconds'] for x in new.values()),'note':'Latency comparison valid only as an approximate same-hardware comparison; compare environments and shared GPU load.'}
out.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result)
