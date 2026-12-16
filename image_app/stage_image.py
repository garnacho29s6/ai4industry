"""Build Docker context from verified FTReady, FT3 E2, without server OCR."""
import argparse,shutil,json,sys,hashlib
from pathlib import Path
from release_v215 import stage,check_runtime,check_overlay
from audit_budget import audit
HERE=Path(__file__).resolve().parent
PROD=('service.py','audit_budget.py','requirements-image.txt')

def make(runtime,adapter,out):
 runtime,adapter,out=map(lambda x:Path(x).resolve(),(runtime,adapter,out))
 check_runtime(runtime,adapter);check_overlay()
 required=('tesseract.min.js','worker.min.js','lang/vie.traineddata.gz','lang/eng.traineddata.gz','core/tesseract-core-lstm.wasm.js','core/tesseract-core-lstm.wasm','core/tesseract-core-simd-lstm.wasm.js','core/tesseract-core-simd-lstm.wasm')
 missing=[x for x in required if not (HERE/'web'/'assets'/x).is_file() or not (HERE/'web'/'assets'/x).stat().st_size]
 if missing:raise RuntimeError('Prepare browser OCR assets first: bash image_app/web/prepare_offline.sh; missing '+', '.join(missing))
 report=audit(runtime/'models',adapter,runtime)
 if not report['checkpoint_budget_pass']:raise RuntimeError('Budget unresolved: '+json.dumps(report))
 # Block raw benchmark/training artifacts; source-only manifest files are retained for integrity.
 mf=json.loads((runtime/'release_manifest.json').read_text())
 for rel in mf:
  if rel.startswith(('benchmark/','tests/','training/','data/')) and Path(rel).suffix not in ('.py','.md','.txt'):raise RuntimeError('Evaluation artifact in signed release: '+rel)
 stage(runtime,adapter,out,True,'v215_balanced')
 (out/'image_app').mkdir()
 for rel in PROD:
  p=out/'image_app'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(HERE/rel,p)
 shutil.copytree(HERE/'web',out/'image_app'/'web',ignore=shutil.ignore_patterns('*.part','__pycache__'))
 for rel in ('Dockerfile','render_compose.py'):shutil.copy2(HERE/rel,out/rel)
 (out/'.dockerignore').write_text('**/__pycache__/\n**/*.pyc\n**/.git/\n**/logs/\n**/.cache/\n')
 (out/'parameter_budget.json').write_text(json.dumps(report,indent=2))
 print('Docker context prepared:',out)
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument('--'+x,type=Path,required=True) for x in ('runtime','adapter','out')];a=p.parse_args();make(a.runtime,a.adapter,a.out)
