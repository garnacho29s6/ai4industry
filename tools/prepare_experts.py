"""Network setup only. Public snapshots resolved once to commit, then cached with hashes."""
import json,os,re,shutil,zipfile
from pathlib import Path
from urllib.request import urlopen,Request
from prepare_nli_snapshot import sha,prepare as prepare_nli
REPOS={'semviqa':'SemViQA/tc-infoxlm-viwikifc','vimrc':'SemViQA/vi-mrc-large-viwikifc'}
WHEEL='semviqa-1.1.10-py2.py3-none-any.whl'
WHEEL_SHA='d265c0008e9bc88892a35885a7c18a77143bf13e80b9ec89558bd61dac1f819f'
ALLOWED={'config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','sentencepiece.bpe.model','sentencepiece.model','spm.model','vocab.json','merges.txt','added_tokens.json','README.md','LICENSE','LICENSE.md','LICENSE.txt'}
def fetch(url):
 return urlopen(Request(url,headers={'User-Agent':'AI4Industry-QA/1.0'}),timeout=120)
def download(url,p,digest=None,size=None):
 if p.is_file() and digest and sha(p)==digest:return
 tmp=p.with_name(p.name+'.partial')
 with fetch(url) as r,tmp.open('wb') as f:shutil.copyfileobj(r,f,1<<20)
 if (digest and sha(tmp)!=digest) or (size is not None and tmp.stat().st_size!=size):tmp.unlink(missing_ok=True);raise ValueError('Download integrity: '+p.name)
 os.replace(tmp,p)
def prepare(cache,key):
 cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
 if key=='mdeberta':return prepare_nli(cache)
 repo=REPOS[key];pin=cache/(key+'-pin.json')
 if pin.exists():
  m=json.loads(pin.read_text());rev=m['revision'];assert m['model']==repo
 else:
  with fetch(f'https://huggingface.co/api/models/{repo}') as f:m=json.load(f)
  rev=m['sha']
  if not re.fullmatch('[0-9a-f]{40}',rev):raise ValueError('invalid revision')
  pin.write_text(json.dumps({'model':repo,'revision':rev}))
 if not re.fullmatch('[0-9a-f]{40}',rev):raise ValueError('invalid revision')
 dest=cache/(key+'-'+rev[:12]);dest.mkdir(exist_ok=True);mp=dest/'snapshot_manifest.json'
 if mp.exists():
  m=json.loads(mp.read_text())
  if m.get('revision')==rev and m.get('model')==repo and m.get('license')=='mit' and {'config.json','model.safetensors'}<=set(m['files'])<=ALLOWED and all((dest/k).is_file() and sha(dest/k)==v for k,v in m['files'].items()):return dest
 with fetch(f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true') as f:meta=json.load(f)
 if meta['sha']!=rev or meta.get('gated') or meta.get('private'):raise ValueError('snapshot not public')
 license=(meta.get('cardData') or {}).get('license')
 if license!='mit' and 'license:mit' not in meta.get('tags',[]):raise ValueError('MIT license not verified')
 entries={x['rfilename']:x for x in meta['siblings'] if x['rfilename'] in ALLOWED}
 if not {'config.json','model.safetensors','tokenizer_config.json'}<=set(entries) or not set(entries)&{'tokenizer.json','sentencepiece.bpe.model','sentencepiece.model','spm.model','vocab.json'}:raise ValueError('missing safe model/tokenizer files')
 for name,entry in entries.items():
  digest=(entry.get('lfs') or {}).get('sha256')
  if name=='model.safetensors' and not digest:raise ValueError('missing upstream weight digest')
  print('Expert download',key,name,flush=True);download(f'https://huggingface.co/{repo}/resolve/{rev}/{name}',dest/name,digest,entry.get('size'))
 m={'model':repo,'revision':rev,'license':'mit','files':{k:sha(dest/k) for k in entries},'upstream_weight_sha256':entries['model.safetensors']['lfs']['sha256']};mp.write_text(json.dumps(m,indent=2));return dest
def prepare_wheel(cache):
 dest=Path(cache)/WHEEL
 if not dest.is_file() or sha(dest)!=WHEEL_SHA:
  with fetch('https://pypi.org/pypi/semviqa/1.1.10/json') as f:meta=json.load(f)
  info=next(x for x in meta['urls'] if x['filename']==WHEEL)
  if info['digests']['sha256']!=WHEEL_SHA:raise ValueError('SemViQA wheel identity')
  download(info['url'],dest,WHEEL_SHA,info['size'])
 return dest


def prepare_sem_backbone(snapshot,cache):
    """Only config is downloaded; the TC checkpoint already contains backbone weights."""
    repo=json.loads((Path(snapshot)/'config.json').read_text()).get('model_name')
    if repo not in ('microsoft/infoxlm-large',):raise ValueError('Unsupported SemViQA backbone: '+str(repo))
    cache=Path(cache);dest=cache/'semviqa-backbone-config';dest.mkdir(exist_ok=True)
    manifest=dest/'manifest.json';config=dest/'config.json'
    if manifest.exists() and config.exists():
        m=json.loads(manifest.read_text())
        if m.get('repo')==repo and re.fullmatch('[0-9a-f]{40}',m.get('revision','')) and sha(config)==m.get('sha256'):return dest
    with fetch(f'https://huggingface.co/api/models/{repo}') as f:meta=json.load(f)
    rev=meta['sha']
    if not re.fullmatch('[0-9a-f]{40}',rev) or meta.get('gated') or meta.get('private'):raise ValueError('Invalid backbone identity')
    download(f'https://huggingface.co/{repo}/resolve/{rev}/config.json',config)
    c=json.loads(config.read_text())
    if c.get('model_type')!='xlm-roberta' or c.get('hidden_size')!=1024 or c.get('num_hidden_layers')!=24:raise ValueError('Unexpected backbone architecture')
    manifest.write_text(json.dumps({'repo':repo,'revision':rev,'sha256':sha(config)},indent=2));return dest
