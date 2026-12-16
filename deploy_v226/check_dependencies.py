import json,subprocess,sys
from pathlib import Path
p=Path(sys.argv[2]);current={x['name'].lower().replace('_','-'):x['version'] for x in json.loads(subprocess.check_output([sys.executable,'-m','pip','list','--format=json']))}
if sys.argv[1]=='snapshot':p.write_text(json.dumps(current,sort_keys=True,indent=2))
else:
 old=json.loads(p.read_text());changes={k:(v,current.get(k)) for k,v in old.items() if current.get(k)!=v}
 if changes:raise SystemExit(f'Baseline dependency changed: {changes}')
 print('Preserved',len(old),'baseline distributions. Added:',{k:v for k,v in current.items() if k not in old})
