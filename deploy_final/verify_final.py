import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'deploy_final/final_manifest.json').read_text())
for n,h in m.items():
    if hashlib.sha256((root/n).read_bytes()).hexdigest()!=h:raise ValueError('Final RC hash mismatch: '+n)
print('FINAL RC MANIFEST:',len(m),'verified')
