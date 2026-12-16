import json,sys
from pathlib import Path
rows=[json.loads(s.removeprefix('GUARD_NATIVE ')) for s in Path(sys.argv[1]).read_text().splitlines() if s.startswith('GUARD_NATIVE ')]
expected={'frame','frame-prose','end-to-end','bit','prop','nyquist','shannon','scope'}
assert len(rows)==22 and len({r['id'] for r in rows})==22
active={r['id'] for r in rows if str(r.get('rule')).startswith('v226_guard_')}
assert active==expected,(active,expected)
assert all(r['after']=='solved' for r in rows if r['id'] in active)
print('NATIVE GUARD PASS',len(active))
