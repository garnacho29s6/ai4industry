import copy,json,os,sys,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
from cases30 import ROOT,build,gold
sys.path.insert(0,str(ROOT/'image_app'))
from fullbook.bridge import blocks,runtime_binding
from dev30_shadow.integration import RuntimeShadow,canonical

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    _,cls.proof,cls.full=build()
    # Construct a synthetic runtime manifest to test the actual binder, NOT FTReady.
    cls.t=tempfile.TemporaryDirectory();root=Path(cls.t.name);p=root/'D1_draft/blocks.jsonl';p.parent.mkdir()
    p.write_text(''.join(json.dumps(dict(b,id=i),ensure_ascii=False)+'\n' for i,b in blocks().items()));(root/'release_manifest.json').write_text(json.dumps({'D1_draft/blocks.jsonl':hashlib.sha256(p.read_bytes()).hexdigest()}))
    cls.binding=runtime_binding(str(root));assert len(cls.binding['matched_blocks'])==len(blocks())
    cls.s=RuntimeShadow(cls.binding)
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def test_all_proof_routes(self):
    bad=[];n=0
    for c in self.proof:
        r=self.s.inspect(c['raw']);g=gold(c)
        if r['candidate']!=g or (r['candidate'] is not None and not set(c['records'])<=set(r['proof_ids'])):bad.append((c['id'],g,r['candidate'],r['reason']))
        self.assertFalse(r['automatic_answer_allowed']);self.assertEqual(r['model_calls'],0);n+=1
    print('DEV30_LOCAL_PROOFS',n,'bad',bad[:10]);self.assertEqual(bad,[])
 def test_missing_mismatched_binding(self):
    c=next(x for x in self.proof if x['suite']=='v298');r=self.s.inspect(c['raw']);self.assertEqual(r['candidate'],'A')
    from fullbook.compiler.contract import records
    bid=set(records('facts')[c['records'][0].split(':')[1]]['source']['block_ids']);old=self.s.binding
    try:
        self.s.binding={**old,'matched_blocks':old['matched_blocks']-bid};self.assertIsNone(self.s.inspect(c['raw'])['candidate'])
        self.s.binding={**old,'mismatched_blocks':frozenset(bid),'matched_blocks':old['matched_blocks']-bid};self.assertIsNone(self.s.inspect(c['raw'])['candidate'])
    finally:self.s.binding=old
 def test_visual_and_malformed(self):
    q=self.proof[0]['raw'];self.assertIsNone(self.s.inspect(q,{'visual_tokens':1})['candidate']);self.assertIsNone(self.s.inspect(q,{'image_assets':['x']})['candidate']);self.assertIsNone(self.s.inspect('bad input')['candidate']);self.assertIsNone(self.s.inspect(q.replace('Câu 1.',''))['candidate'])
 def test_comparison_and_no_mutation(self):
    c=self.proof[0];b={'valid':True,'canonical_answer':'B','answer':'B','route':'OWC','method':'generation'};before=copy.deepcopy(b);r=self.s.inspect(c['raw'],b);self.assertEqual(b,before);self.assertEqual(r['candidate'],'A');self.assertFalse(r['agreement']);self.assertTrue(r['baseline_unchanged'])
 def test_no_missing_source_initialization(self):
    with self.assertRaises(ValueError):RuntimeShadow(None)
    with self.assertRaises(ValueError):RuntimeShadow({'matched_blocks':{'invented'}})
 def test_entrypoint_isolation_and_exception(self):
    import service
    original=service.Service;response={'valid':True,'answer':'B','canonical_answer':'B'}
    def init(s,ai):s.fullbook_binding=None
    with patch.object(original,'__init__',init),patch.object(original,'solve',return_value=response),patch.dict(os.environ,{'AI4I_DEV30_SHADOW':'off'}):
        import dev30_service
        a=dev30_service.ShadowService(None);self.assertIs(a.solve(self.proof[0]['raw']),response)
        class Broken:
            def inspect(self,*args):raise RuntimeError('test')
        a._dev30=Broken();self.assertIs(a.solve(self.proof[0]['raw']),response)
        a._dev30=self.s;self.assertIs(a.solve(self.proof[0]['raw']),response);self.assertEqual(response['answer'],'B');self.assertEqual(dev30_service.verify_shadow(),len(json.loads((ROOT/"overlay/dev30_shadow/manifest.json").read_text())))
    service.Service=original
 def test_runtime_binding_rejects_changed_manifest_bytes(self):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);p=root/'blocks.jsonl';p.write_text('not verified');(root/'release_manifest.json').write_text(json.dumps({'blocks.jsonl':'0'*64}));b=runtime_binding(str(root));self.assertFalse(b['matched_blocks'])
        with self.assertRaises(ValueError):RuntimeShadow(b)
 def test_qa_http_contract(self):
    import asyncio,httpx,dev30_service,service
    original=dev30_service._instance
    class Mock:
        _dev30=self.s;_shadow_error=None
        import threading
        _shadow_lock=threading.Lock()
    dev30_service._instance=Mock()
    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=dev30_service.app,client=('127.0.0.1',12345)),base_url='http://test') as c:
            with patch.dict(os.environ,{'AI4I_DEV30_QA':'off'}):self.assertEqual((await c.get('/api/dev30/status')).status_code,404)
            with patch.dict(os.environ,{'AI4I_DEV30_QA':'on'}):
                self.assertTrue((await c.get('/api/dev30/status')).json()['ready']);r=await c.post('/api/dev30/audit',json={'raw':self.proof[0]['raw']});self.assertEqual(r.status_code,200);self.assertEqual(r.json()['candidate'],'A');self.assertFalse(r.json()['automatic_answer_allowed']);self.assertEqual((await c.post('/api/dev30/audit',json={'raw':self.proof[0]['raw'],'binding':{'matched_blocks':[]}})).status_code,422)
        with patch.dict(os.environ,{'AI4I_DEV30_QA':'on'}):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=dev30_service.app,client=('10.0.0.5',12345)),base_url='http://test') as c:self.assertEqual((await c.get('/api/dev30/status')).status_code,404)
    try:asyncio.run(check())
    finally:dev30_service._instance=original;service.Service=dev30_service._original
 def test_canonical(self):
    self.assertEqual(canonical(['B','A'],'multi_answer','ABCD'),'AB');self.assertEqual(canonical(False,'true_false','AB'),'B');self.assertIsNone(canonical('A,A','multi_answer','ABCD'));self.assertIsNone(canonical('D','single_choice','AB'))
if __name__=='__main__':unittest.main(verbosity=2)
