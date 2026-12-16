"""Materialize source evidence and check the production overlay without GPU."""
from pathlib import Path
import json, os, subprocess, sys, shutil
root = Path(__file__).resolve().parents[1]
os.chdir(root)
subprocess.run([sys.executable, 'tests/materialize_reviewed_evidence.py'], check=True)
sys.path.insert(0, str(root/'overlay'))
from release_v215 import check_overlay
manifest = check_overlay()
print('PRODUCTION MANIFEST:', len(manifest), 'verified')
count = 0
for directory in ('image_app', 'overlay', 'tests', 'deploy', 'deploy_v226', 'tools'):
    for p in (root/directory).rglob('*.py'):
        compile(p.read_bytes(), str(p), 'exec')
        count += 1
print('PYTHON SYNTAX:', count, 'verified')
if shutil.which('node'):
    subprocess.run(['node', '--check', 'image_app/web/app.js'], check=True)
    subprocess.run(['node', 'tests/check_ui_btc.js'], check=True)
else:
    print('Node.js unavailable: JS static check not run')
print('SOURCE CHECK PASS (not a GPU test)')
