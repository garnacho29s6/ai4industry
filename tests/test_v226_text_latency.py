"""Scope-index regression. Timing observations are reported, not hardware-independent assertions."""
import json,os,statistics,time,unittest
from pathlib import Path
from unittest.mock import patch
from fullbook.compiler import text_reasoning as tr,text_semantic as sem
from fullbook.bridge import blocks,norm,has
from sample_parser import split_sample
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset(tr.records('diagram_assets'))}
CASE=next(c for c in json.loads((Path(__file__).parent/'v226_dev2_text_cases.json').read_text()) if c['id']=='dev2-text-12')
_,stem,opts=split_sample(CASE['raw']);Q={'question':stem,'options':opts,'question_type':'multi_answer'}
class ScopeLatency(unittest.TestCase):
 @classmethod
 def setUpClass(cls):tr.warmup()
 def test_scope_equivalence(self):
    rows,_,entities,_=sem.ranking_index();tables,_,_=tr.navigation();scoped=sem.scope_index()
    # Verify all scope postings against the former predicate, not just the known failure.
    for e in entities:
        expected=set()
        for key,(r,_,ent) in rows.items():
            k=key[0]
            if k not in ('facts','relationships','table_cells') or (k=='relationships' and r.get('asset_id')):continue
            if k=='table_cells':
                heading=' '.join(' '.join(x) for x in r.get('protocol_scope',[]) if isinstance(x,list));caption=tables.get(r['table_id'],{}).get('caption') or ''
                ok=has(norm(heading+' '+caption),e) or e in r.get('entity',[])
            else:ok=ent==e or (isinstance(ent,str) and (has(norm(ent),e) or has(norm(e),ent)))
            if ok:expected.add(key)
        self.assertEqual(scoped[e],expected,e)
 def test_default_budget_packet(self):
    times=[]
    with patch.dict(os.environ,{'AI4I_V226_TEXT_RANK':'contrastive'}):
        for _ in range(10):
            r=tr.probe(Q,B);times.append(r['latency_ms']);self.assertEqual(r.get('ranker'),'contrastive');self.assertEqual(r['status'],'evidence');self.assertIn('b00441',tr.context_packet(r,''));self.assertIsNone(r['candidate'])
    print('DEV212_TARGET_CPU',json.dumps({'n':len(times),'p50_ms':statistics.median(times),'max_ms':max(times),'budget_ms':100}))
 def test_timeout_remains_fail_closed(self):
    with patch.dict(os.environ,{'AI4I_V226_TEXT_RANK':'contrastive'}),patch.object(sem,'retrieve_options',return_value=({},{})),patch.object(tr.time,'monotonic',side_effect=[1.0,1.101,1.102]):
        r=tr.probe(Q,B)
    self.assertEqual(r['reason'],'budget exceeded');self.assertEqual(r['ranker'],'contrastive');self.assertEqual(tr.context_packet(r,''),'');self.assertFalse(r['automatic_answer_allowed'])
if __name__=='__main__':unittest.main(verbosity=2)
