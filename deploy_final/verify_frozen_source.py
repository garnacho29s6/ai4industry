"""Verify every file in the frozen source package; no model or GPU needed."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'deploy_final/frozen_source_manifest.json').read_text(encoding='utf-8'))
for name,expected in m['files'].items():
    p=(root/name).resolve()
    if not p.is_relative_to(root) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
        raise SystemExit('FROZEN SOURCE MISMATCH: '+name)
if m.get('candidate'):
    print(f"CANDIDATE SOURCE: {len(m['files'])} verified; {m['candidate']}; parent tested ZIP {m['tested_source_sha256']}; candidate GPU not verified")
else:
    print(f"FROZEN SOURCE: {len(m['files'])} verified; original tested ZIP {m['tested_source_sha256']}")
