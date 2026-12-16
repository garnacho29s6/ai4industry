"""Host-side setup only, pinned snapshot, safetensors only; inference is offline."""
import hashlib,json,os,shutil,tempfile
from pathlib import Path
from urllib.request import Request,urlopen
MODEL='MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7'
REVISION='f05319d93e3a4c88671083c13137726936be08a2'
FILES=('config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spm.model','added_tokens.json','README.md')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def prepare(cache):
 cache=Path(cache);cache.mkdir(parents=True,exist_ok=True);dest=cache/('mdeberta-'+REVISION[:12]);dest.mkdir(exist_ok=True);mp=dest/'snapshot_manifest.json'
 if mp.is_file():
  try:
   m=json.loads(mp.read_text())
   if m['model']==MODEL and m['revision']==REVISION and set(m['files'])==set(FILES) and all(sha(dest/k)==v for k,v in m['files'].items()):return dest
  except (OSError,ValueError,KeyError):pass
 # Check upstream LFS SHA256 for the weights, not just a local digest of unknown bytes.
 url=f'https://huggingface.co/api/models/{MODEL}/revision/{REVISION}?blobs=true'
 with urlopen(Request(url,headers={'User-Agent':'AI4Industry-QA/1.0'}),timeout=60) as r:meta=json.load(r)
 if meta.get('sha')!=REVISION:raise ValueError('HF revision mismatch')
 siblings={x['rfilename']:x for x in meta['siblings']}
 if not set(FILES)<=set(siblings):raise ValueError('HF file inventory mismatch')
 for name in FILES:
  entry=siblings[name];p=dest/name;want=(entry.get('lfs') or {}).get('sha256');size=entry.get('size')
  if name=='model.safetensors' and not want:raise ValueError('missing upstream weight digest')
  if p.is_file() and want and sha(p)==want:continue
  tmp=dest/(name+'.partial');print('NLI download',name,flush=True)
  with urlopen(Request(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}',headers={'User-Agent':'AI4Industry-QA/1.0'}),timeout=120) as r,tmp.open('wb') as f:shutil.copyfileobj(r,f,1<<20)
  if (size is not None and tmp.stat().st_size!=size) or (want and sha(tmp)!=want):tmp.unlink(missing_ok=True);raise ValueError('HF file checksum '+name)
  os.replace(tmp,p)
 m={'model':MODEL,'revision':REVISION,'files':{k:sha(dest/k) for k in FILES},'upstream_weight_sha256':siblings['model.safetensors']['lfs']['sha256']};mp.write_text(json.dumps(m,indent=2));return dest
