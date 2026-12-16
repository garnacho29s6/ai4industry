"""Pinned safe model setup on host; inference stays offline."""
import json,os,shutil,time
from pathlib import Path
from prepare_experts import fetch,download
# Runner inserts tests/dev29 before import.
from models import SPECS,FILES,sha

def prepare(cache,key):
 s=SPECS[key];dest=Path(cache)/('dev29-'+key+'-'+s['revision'][:12]);dest.mkdir(parents=True,exist_ok=True);mp=dest/'snapshot_manifest.json'
 if mp.is_file():
  try:
   m=json.loads(mp.read_text());fs=m['files']
   if all(m[k]==s[k] for k in ('repo','revision','license','sha256')) and {'config.json','tokenizer_config.json','model.safetensors'}<=set(fs)<=FILES and fs['model.safetensors']==s['sha256'] and all(sha(dest/k)==v for k,v in fs.items()) and set(x.name for x in dest.iterdir())==set(fs)|{mp.name}:return dest
  except (OSError,ValueError,KeyError):pass
 with fetch(f'https://huggingface.co/api/models/{s["repo"]}/revision/{s["revision"]}?blobs=true') as f:meta=json.load(f)
 if meta.get('sha')!=s['revision'] or meta.get('private') or meta.get('gated'):raise ValueError('not pinned public snapshot')
 if (meta.get('cardData') or {}).get('license')!=s['license'] and 'license:'+s['license'] not in meta.get('tags',[]):raise ValueError('license not verified')
 entries={x['rfilename']:x for x in meta['siblings'] if x['rfilename'] in FILES}
 if not {'config.json','tokenizer_config.json','model.safetensors','tokenizer.json'}<=set(entries):raise ValueError('required tokenizer/model missing')
 if (entries['model.safetensors'].get('lfs') or {}).get('sha256')!=s['sha256']:raise ValueError('upstream SHA mismatch')
 for name,entry in entries.items():
  digest=(entry.get('lfs') or {}).get('sha256');size=entry.get('size')
  if not isinstance(size,int) or size<=0:raise ValueError('missing size')
  print('DEV29 snapshot',key,name,flush=True)
  for attempt in range(2):
   try:download(f'https://huggingface.co/{s["repo"]}/resolve/{s["revision"]}/{name}',dest/name,digest,size);break
   except Exception:
    if attempt:raise
    time.sleep(2)
 m={k:s[k] for k in ('repo','revision','license','sha256')};m['files']={name:sha(dest/name) for name in entries}
 # Remove only stale partials created by this downloader, never user data.
 for name in entries:(dest/(name+'.partial')).unlink(missing_ok=True)
 if set(x.name for x in dest.iterdir())-set(entries)-{mp.name}:raise ValueError('unlisted cache files; use a clean snapshot folder')
 tmp=mp.with_suffix('.tmp');tmp.write_text(json.dumps(m,indent=2));os.replace(tmp,mp);return dest
