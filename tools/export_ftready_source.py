"""Run inside the pinned base image. stdout is a ZIP; no inference or network."""
import hashlib, io, json, sys, zipfile
from pathlib import Path, PurePosixPath
ROOT = Path('/app/runtime').resolve()
PIN = 'f16b2546d0ae042f66c7feebad3752f13d4d12570355afc1715ea8da26687e23'
BASE = 'garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0'
manifest_bytes = (ROOT/'release_manifest.json').read_bytes()
assert hashlib.sha256(manifest_bytes).hexdigest() == PIN, 'wrong runtime manifest'
manifest = json.loads(manifest_bytes)
excluded = {'models','indexes','training','benchmark','benchmarks','tests','data','logs','assets','checkpoints','__pycache__','.git'}
allowed = {'.py','.sh','.js','.ts','.html','.css','.toml','.ipynb'} - {'.ipynb'}
exported = {}
mem = io.BytesIO()
with zipfile.ZipFile(mem, 'w', zipfile.ZIP_DEFLATED) as z:
    for name, expected in sorted(manifest.items()):
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError(f'invalid manifest path {name}')
        if any(part.casefold() in excluded or part.startswith('.') for part in rel.parts):
            continue
        if rel.suffix.lower() not in allowed and rel.name not in ('requirements.txt','LICENSE','LICENSE.txt','README.md','pyproject.toml','setup.cfg'):
            continue
        p = (ROOT/name).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file():
            raise ValueError(f'missing or unsafe source {name}')
        b = p.read_bytes()
        actual = hashlib.sha256(b).hexdigest()
        if actual != expected:
            raise ValueError(f'source hash mismatch {name}')
        z.writestr('runtime/'+name, b)
        exported[name] = actual
    if not any(n.startswith('ai4industry/') and n.endswith('.py') for n in exported):
        raise ValueError('No manifest-verified ai4industry Python package found; inspect runtime layout')
    z.writestr('runtime/release_manifest.json', manifest_bytes)
    z.writestr('source_export_manifest.json', json.dumps({'base_image':BASE,'runtime_manifest_sha256':PIN,'exported_files':exported,'exported_count':len(exported),'omitted_manifest_entries':len(manifest)-len(exported),'scope':'Manifest-listed source only, not complete runtime. Review rights and sensitive content before sharing.'},indent=2)+'\n')
sys.stderr.write(f'Exported {len(exported)} verified source files\n')
sys.stdout.buffer.write(mem.getvalue())
