import json, unittest, re, itertools
from pathlib import Path
from formula_engine import run
from knowledge_api import table_cell, fact_evidence
P=Path(__file__).parent
load=lambda n:json.loads((P/n).read_text())
readl=lambda n:[json.loads(l) for l in (P/n).read_text().splitlines()]
def norm(s):return re.sub(r'\s+','',s.replace('**','').replace('−','-').replace('μ','µ').replace('`',''))
class ReviewTests(unittest.TestCase):
 def test_all_cell_audit_records(self):
  tables={t['id']:t for t in load('table_inventory.json')};rows=readl('table_cell_audit.jsonl');keys={(r['table_id'],r['row'],r['column']) for r in rows}
  expected={(t['id'],i,j) for t in tables.values() for i,row in enumerate(t['rows']) for j,_ in enumerate(row)}
  self.assertEqual(len(rows),1660);self.assertEqual(keys,expected)
  for r in rows:
   t=tables[r['table_id']];i,j=r['row'],r['column'];self.assertEqual(r['value'],t['rows'][i][j]);self.assertEqual(r['status'],t['cell_status'][i][j]);self.assertFalse(r['automatic_answer_allowed']);self.assertTrue(all((P/x).is_file() for x in r['evidence_files']))
 def test_independent_numeric_matrix(self):
  tables={t['id']:t for t in load('table_inventory.json')};refs=load('table_numeric_reference.json');self.assertEqual(len(refs),650)
  self.assertEqual(len({(r['table_id'],r['row'],r['column']) for r in refs}),650)
  for r in refs:
   t=tables[r['table_id']];actual=t['rows'][r['row']][r['column']];self.assertEqual(norm(actual),norm(r['independent_reference']));self.assertEqual(t['independent_comparison'][r['row']][r['column']],'matched')
 def test_math_ledger(self):
  blocks={r['block_id']:r for r in readl('source_blocks.jsonl')};ledger=readl('block_math_coverage.jsonl');self.assertEqual(len(ledger),1630);self.assertEqual({r['block_id'] for r in ledger},set(blocks));self.assertEqual(len(load('inline_math_inventory.json')),261)
  for s in load('inline_math_inventory.json'):self.assertEqual(blocks[s['block_id']]['text'][s['start']:s['end']],s['expression'])
  for r in load('formula_registry.json'):
   self.assertTrue(all((P/x).is_file() for x in r['source']['evidence_files']));self.assertFalse(r['automatic_answer_allowed'])
 def test_explicit_source_conflicts(self):
  self.assertEqual(table_cell('table_b01139',4,2)['status'],'printed_conflict');self.assertEqual(table_cell('table_b01390',5,2)['status'],'printed_conflict')
  self.assertEqual(table_cell('table_b00709',3,2)['raw_value'],'');self.assertFalse(table_cell('table_b01139',4,2)['automatic_answer_allowed'])
  self.assertEqual(table_cell('table_b01212',22,7)['raw_value'],'(1)');self.assertIn('984-785',' '.join(table_cell('table_b01212',22,7)['review_notes']))
 def test_bit_stuff_round_trip(self):
  for n in range(1,10):
   for x in itertools.product('01',repeat=n):
    d=''.join(x)
    for a,b in [('stuff_can','destuff_can'),('stuff_ones','destuff_ones')]:
     p={'threshold':5} if a=='stuff_ones' else {};s=run(a,{'data':d,**p})['value'];self.assertEqual(run(b,{'data':s,**p})['value'],d)
 def test_original_block_bytes(self):
  # Content provenance remains separate from table corrections.
  self.assertTrue(all(r['automatic_answer_allowed'] is False for r in readl('source_blocks.jsonl')))
