"""Stage only runtime files, never benchmark or report data."""
import hashlib,json,shutil,sys
from pathlib import Path
src=Path(sys.argv[1]);app=Path(sys.argv[2]);ov=app/'overlay';dst=app/'image_app'
m=json.loads((src/'overlay/production_manifest.json').read_text())
for name,h in m.items():
    f=src/'overlay'/name
    if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise RuntimeError('production hash '+name)
    d=ov/name;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,d)
shutil.copy2(src/'overlay/production_manifest.json',ov/'production_manifest.json')
for n in ('dev30_shadow','dev40_visual'):
    d=ov/n
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src/'overlay'/n,d,ignore=shutil.ignore_patterns('__pycache__'))
for n in ('compat51.py','planner52.py','bitplan52.py','gate52.py'):shutil.copy2(src/'overlay'/n,ov/n)
for n in ('service.py','dev30_service.py','dev34_service.py','dev40_service.py','dev51_service.py'):shutil.copy2(src/'image_app'/n,dst/n)
# Keep offline Tesseract and language assets already present in pinned FTReady.
for n in ('app.js','index.html','style.css'):shutil.copy2(src/'image_app/web'/n,dst/'web'/n)
print('Final overlay installed; original OCR assets preserved')
