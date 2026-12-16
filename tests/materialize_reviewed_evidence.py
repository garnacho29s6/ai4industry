from pathlib import Path
import zipfile,hashlib,json,re
root=Path(__file__).resolve().parent.parent
bank=root/'overlay/fullbook'; tests=root/'tests'
m=json.loads((tests/'fullbook_original_manifest.json').read_text())
expected={k:v for k,v in m.items() if re.fullmatch(r'evidence_pages/pdf_[0-9]+\.png',k)}
assert len(expected)==140
seen=set()
for part in sorted(tests.glob('reviewed_evidence_*.zip')):
    with zipfile.ZipFile(part) as z:
        for info in z.infolist():
            k=info.filename
            assert k in expected and k not in seen,k
            data=z.read(info);assert hashlib.sha256(data).hexdigest()==expected[k],k
            p=bank/k;p.parent.mkdir(exist_ok=True);p.write_bytes(data);seen.add(k)
assert seen==set(expected)
print('REVIEWED EVIDENCE:',len(seen),'verified')
