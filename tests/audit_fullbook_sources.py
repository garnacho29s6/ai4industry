import json,collections
from pathlib import Path
from fullbook import bridge
names=('knowledge.json','verified_formulas.json','verified_facts.json','advanced_formula_kb.json','reviewed_formulas.json','facts_v214.json')
b=bridge.blocks();tot=collections.Counter();out={}
def walk(o):
 if isinstance(o,dict):
  if isinstance(o.get('source'),dict):yield o['source']
  for v in o.values():yield from walk(v)
 elif isinstance(o,list):
  for v in o:yield from walk(v)
for n in names:
 counts=collections.Counter()
 for s in walk(json.loads((bridge.BASE.parent/n).read_text())):
  ids=s.get('block_ids') or ([s['block_id']] if 'block_id' in s else [])
  pages=s.get('pdf_pages') or ([s['pdf_page']] if 'pdf_page' in s else [])
  if not ids:counts['no_block_id']+=1;continue
  if any(x not in b for x in ids):counts['missing_block']+=1;continue
  if pages and not set(pages)<=set(y for x in ids for y in b[x]['pdf_pages']):counts['page_mismatch']+=1
  else:counts['id_page_match']+=1
 out[n]=dict(counts);tot.update(counts)
print(json.dumps({'by_file':out,'total':dict(tot),'scope':'overlay references vs handoff; not independent cell verification'},ensure_ascii=False,indent=2))
if tot['missing_block'] or tot['page_mismatch']:raise SystemExit('source identity conflict')
