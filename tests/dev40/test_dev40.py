import sys,unittest,json,tempfile,hashlib,copy,time,statistics
from pathlib import Path
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[2]
for x in ('overlay','image_app','tests/dev40'):sys.path.insert(0,str(ROOT/x))
from cases40 import cases,http_cases,raw,tf
from dev40_visual.planner import VisualPlanner,verified_asset_binding,P
from dev40_visual.gate import VisualGate,authorize
from dev30_shadow.integration import canonical
from sample_parser import split_sample
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.m=json.loads((P/'review.json').read_text());cls.binding={'matched_assets':set(cls.m['assets'])};cls.p=VisualPlanner(cls.binding);cls.cases=cases()
 def test_all_cases(self):
    for c in self.cases:
        with self.subTest(id=c['id']):
            r=self.p.inspect(c['raw']);self.assertEqual(r['candidate'],c['answer']);self.assertFalse(r['automatic_answer_allowed']);self.assertEqual(r['model_calls'],0)
            if c['answer'] is not None:self.assertTrue(set(c['records'])<=set(r['proof_ids']))
 def test_swaps(self):
    for c in self.cases:
        if c['answer'] is None:continue
        (_,kind),s,opts=split_sample(c['raw'])
        if kind=='true_false':continue
        keys=list(opts)[::-1];q=raw(s,[opts[k] for k in keys],kind);g=''.join(k for k,v in zip('ABCD',keys) if v in c['answer']);self.assertEqual(self.p.inspect(q)['candidate'],g,c['id'])
 def test_binding(self):
    for a in self.m['assets']:
        x=VisualPlanner({'matched_assets':set(self.m['assets'])-{a}});y=VisualPlanner(dict(self.binding,conflicting_assets=[a]));
        for c in self.cases:
            q=c['raw'];r=self.p.inspect(q)
            if r['candidate'] and r['asset']==a:
                self.assertIsNone(x.inspect(q)['candidate']);self.assertIsNone(y.inspect(q)['candidate'])
 def test_budget_and_duplicates(self):
    c=self.cases[0];self.assertIsNone(self.p.inspect(c['raw'],0)['candidate']);self.assertIsNone(self.p.inspect(c['raw'],201)['candidate']);self.assertIsNone(self.p.inspect(c['raw'].replace('B. Sai','B. Đúng'))['candidate'])
 def test_source_manifest_real_file(self):
    # Synthetic exact variant metadata tests hash binding mechanism, not real FTReady identity.
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);r='D3/test.webp';f=d/r;f.parent.mkdir();f.write_bytes(b'test');h=hashlib.sha256(f.read_bytes()).hexdigest();(d/'release_manifest.json').write_text(json.dumps({r:h}));m={'assets':{'a':{'variants':[{'path':r,'sha256':h,'budget':384}]}}};b={'matched_assets':['a']};self.assertEqual(verified_asset_binding(d,b,m)[0]['matched_assets'],{'a'});f.write_bytes(b'changed');self.assertFalse(verified_asset_binding(d,b,m)[1]);
 def test_pdf_crop_binding(self):
    from fullbook.bridge import blocks
    ids={'b00175','b00176','b00847','b00848'}
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);(d/'release_manifest.json').write_text('{}')
        binding={'matched_blocks':ids,'matched_assets':set()}
        b,v=verified_asset_binding(d,binding);self.assertEqual(set(b['matched_assets']),{'fig_2_8','fig_3_28'});self.assertEqual(v,{})
        self.assertEqual(set(b['source_crop_bindings']),{'fig_2_8','fig_3_28'})
        planner=VisualPlanner(b);n=0
        for c in self.cases:
            full=self.p.inspect(c['raw'])
            if full['asset'] in b['matched_assets']:
                self.assertEqual(planner.inspect(c['raw'])['candidate'],c['answer'],c['id']);n+=c['answer'] is not None
        self.assertEqual(n,20)
        for bad in [dict(binding,matched_blocks=ids-{'b00175'}),dict(binding,mismatched_blocks={'b00176'}),dict(binding,conflicting_assets={'fig_2_8'}),dict(binding,mismatched_assets={'fig_2_8'})]:
            self.assertNotIn('fig_2_8',verified_asset_binding(d,bad)[0]['matched_assets'])
        tampered=copy.deepcopy(self.m);tampered['assets']['fig_2_8']['crop_sha256']='0'*64
        self.assertNotIn('fig_2_8',verified_asset_binding(d,binding,tampered)[0]['matched_assets'])
        (d/'release_manifest.json').write_text(json.dumps({'D3/resolution_images/fig_2_8_384.webp':'0'*64}))
        self.assertNotIn('fig_2_8',verified_asset_binding(d,binding)[0]['matched_assets'])
 def test_pdf_crop_coexisting_runtime_manifest(self):
    from fullbook.bridge import blocks,runtime_binding
    from dev40_visual.planner import load
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);m={};bpath='knowledge_base/D1_draft/blocks.jsonl';f=d/bpath;f.parent.mkdir(parents=True);f.write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in blocks().values()));m[bpath]=hashlib.sha256(f.read_bytes()).hexdigest()
        for a in ('fig_2_8','fig_3_28'):
            rel='knowledge_base/D3/resolution_images/'+a+'_384.webp';f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(('synthetic alternate '+a).encode());m[rel]=hashlib.sha256(f.read_bytes()).hexdigest()
        def bind():
            (d/'release_manifest.json').write_text(json.dumps(m));runtime_binding.cache_clear();return verified_asset_binding(d,runtime_binding(str(d)))[0]
        b=bind();self.assertEqual(len(b['matched_blocks']),1630);self.assertEqual(set(b['matched_assets']),{'fig_2_8','fig_3_28'});self.assertEqual(b['visual_binding_diagnostics']['fig_2_8']['reason'],'verified_pdf_crop')
        self.assertFalse(b['source_crop_bindings']['fig_2_8']['runtime_image_identity_claimed'])
        planner=VisualPlanner(b);n=0
        for c in self.cases:
            if self.p.inspect(c['raw'])['asset'] in b['matched_assets']:
                self.assertEqual(planner.inspect(c['raw'])['candidate'],c['answer'],c['id']);n+=c['answer'] is not None
        self.assertEqual(n,20)
        rel='knowledge_base/D3/resolution_images/fig_2_8_384.webp';(d/rel).write_bytes(b'tampered');b=bind();self.assertNotIn('fig_2_8',b['matched_assets']);self.assertEqual(b['visual_binding_diagnostics']['fig_2_8']['reason'],'related_runtime_file_conflict')
        del m[rel];known=next(x for x in load('diagram_inventory.json') if x['id']=='fig_2_8')['source']['runtime_variants'][0];rel='knowledge_base/'+known['path'];f=d/rel;f.write_bytes(b'wrong known region');m[rel]=hashlib.sha256(f.read_bytes()).hexdigest();b=bind();self.assertNotIn('fig_2_8',b['matched_assets']);self.assertEqual(b['visual_binding_diagnostics']['fig_2_8']['reason'],'conflicting_runtime_asset')
        runtime_binding.cache_clear()
 def test_gate_modes_and_native(self):
    q=self.cases[0]['raw'];base={'valid':True,'answer':'B'};f=Mock(return_value=base);native=Mock(return_value={})
    for mode in ('off','shadow'):
        g=VisualGate(self.p,mode,native);self.assertIs(g.run(q,f),base)
    native.assert_not_called();g=VisualGate(self.p,'trial',native);r=g.run(q,f);self.assertEqual(r['answer'],'Đ');self.assertTrue(g.last['served']);self.assertEqual(f.call_count,2)
    native.side_effect=RuntimeError('native');self.assertIs(g.run(q,f),base);self.assertTrue(g.tripped);self.assertIs(g.run(q,f),base)
 def test_gate_nonvisual_and_unknown(self):
    f=Mock(return_value={'original':True});n=Mock();g=VisualGate(self.p,'trial',n);q='Câu 1. (Đúng/sai)\nCAN.\nA. Đúng\nB. Sai';self.assertEqual(g.run(q,f),{'original':True});self.assertIsNone(g.last['proof']);n.assert_not_called()
    for c in self.cases:
        if c['answer'] is None:self.assertEqual(g.run(c['raw'],f),{'original':True});self.assertFalse(g.last['served']);
    n.assert_not_called()
 def test_native_format_multi(self):
    c=next(c for c in self.cases if c['id']=='osi-multi');r=VisualGate(self.p,'trial',Mock(return_value={})).run(c['raw'],Mock());self.assertEqual(r['answer'],'A,C');self.assertEqual(r['canonical_answer'],'A,C')
 def test_tampered_proof(self):
    q=self.cases[0]['raw'];p=self.p.inspect(q);self.assertEqual(authorize(q,p,self.p),'A')
    for k,v in [('candidate','B'),('raw_sha256','wrong'),('asset','fig_4_11'),('automatic_answer_allowed',True),('latency_ms',80),('model_calls',1),('proof_ids',[])]:
        self.assertIsNone(authorize(q,dict(p,**{k:v}),self.p),k)
    for action in ('region','missing','state'):
        bad=copy.deepcopy(p)
        if action=='region':bad['checks']['A']['evidence'][0]['bbox']=[0,0,1,1]
        elif action=='missing':bad['checks'].pop('A')
        else:bad['checks']['A']['state']='UNKNOWN'
        self.assertIsNone(authorize(q,bad,self.p),action)
 def test_gpu_gold_preflight(self):
    for c in http_cases(self.cases):
        (_,kind),_,opts=split_sample(c['raw']);self.assertEqual(canonical(','.join(c['answer']),kind,opts),c['answer'])
if __name__=='__main__':unittest.main(verbosity=2)
