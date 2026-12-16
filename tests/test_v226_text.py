"""DEV2 CPU contract tests. Uses source-led fixtures, not competition evaluation.
Runtime provenance is simulated here; native/GPU A/B remains a separate gate.
"""
import unittest,os,types,copy,random,statistics,time,json,contextlib,io
from unittest.mock import patch
from fullbook.compiler import text_reasoning as tr
from fullbook.compiler.constraints import State
from fullbook.bridge import blocks
from fullbook.contract_reference import records
B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset(records('diagram_assets'))}
EMPTY={'matched_blocks':frozenset(),'matched_assets':frozenset()}

def q(stem,options,kind='single_choice'):
    return {'question':stem,'options':dict(zip('ABCDEF',options)),'question_type':kind}

def proposition(r,negated=False):
    return {'subject':r['subject'],'predicate':r['predicate'],'object':r['object'],'scope':r['scope'],'conditions':{**{x:'PASS' for x in r['conditions']},**{x:'FAIL' for x in r['exceptions']}},'negated':negated}

class TextReasoning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):tr.warmup()
    def test_index(self):
        self.assertEqual(tr.warmup()['indexed'],2519)
        self.assertEqual(tr.relationship_index().number_of_edges(),140)
    def test_retrieval_and_permutation(self):
        question=q('Trong CAN, các đặc điểm nào sau đây liên quan đến Data Frame và Remote Frame?', ['khung chuẩn và khung mở rộng','địa chỉ đích cố định cho từng thông báo','tốc độ truyền thống nhất toàn mạng','giao thức lớp ứng dụng'],'multi_answer')
        a=tr.probe(question,B,budget_ms=200);self.assertEqual(a['status'],'evidence');self.assertTrue(any(x['id']=='edge_rule_026' for x in a['evidence']))
        self.assertTrue(all(v['state']=='UNKNOWN' for v in a['checks'].values()));self.assertIsNone(a['candidate'])
        b=tr.probe(q(question['question'],list(reversed(question['options'].values())),'multi_answer'),B,budget_ms=200)
        self.assertEqual([x['id'] for x in a['evidence']],[x['id'] for x in b['evidence']]);self.assertEqual(tr.context_packet(a,''),tr.context_packet(b,''))
        self.assertLessEqual(len(tr.context_packet(a,'')),900)
    def test_table_flags_and_blank(self):
        cells=records('table_cells');flags=tr.navigation()[2]
        for r in cells.values():
            if r['id'] in flags or not str(r['value'] or '').strip():self.assertEqual(tr.exact_cell(r['table_id'],r['row'],r['column'],B)['state'],'UNKNOWN')
        clean=next(r for r in cells.values() if r['id'] not in flags and str(r['value']).strip() and r['review_status']=='v2_independent_normalized_match')
        self.assertEqual(tr.exact_cell(clean['table_id'],clean['row'],clean['column'],B)['state'],'PASS')
        self.assertEqual(tr.exact_cell(clean['table_id'],clean['row'],clean['column'],EMPTY)['state'],'UNKNOWN')
    def test_graph_scope_and_conditions(self):
        r=records('relationships')['edge_rule_026'];p=proposition(r)
        args=[p[x] for x in ('subject','predicate','object','scope')];cs={k:State(v) for k,v in p['conditions'].items()}
        self.assertEqual(tr.direct_relation(*args,cs,B)['state'],'PASS')
        self.assertEqual(tr.direct_relation(*args,{},B)['state'],'UNKNOWN')
        self.assertEqual(tr.direct_relation(*args,cs,EMPTY)['state'],'UNKNOWN')
        self.assertEqual(tr.direct_relation(*args[:3],'unrelated',cs,B)['state'],'UNKNOWN')
        self.assertEqual(tr.direct_relation(args[2],args[1],args[0],args[3],cs,B)['state'],'UNKNOWN')
        self.assertEqual(tr.direct_relation(args[0],args[1],'invented relation',args[3],cs,B)['state'],'UNKNOWN')
    def test_typed_option_three_states(self):
        r=records('relationships');a=proposition(r['edge_rule_026']);b=proposition(r['edge_rule_024']);c=proposition(r['edge_rule_022'],True)
        self.assertEqual(tr.typed_options({'A':a,'B':b,'C':c},'multi_answer',B)['candidate'],['A','B'])
        self.assertEqual(tr.typed_options({'A':a,'B':{**a,'negated':True}},'true_false',B)['candidate'],'A')
        self.assertEqual(tr.typed_options({'A':a,'B':{**a,'negated':True}},'single_choice',B)['candidate'],'A')
        b['conditions']={};self.assertIsNone(tr.typed_options({'A':a,'B':b,'C':c},'multi_answer',B)['candidate'])
        with self.assertRaises(ValueError):tr.typed_options({'A':a,'B':c},'true_false',B)
    def test_diagram_asset_required(self):
        r=next(r for r in records('relationships').values() if r.get('asset_id') and not set(r['source']['pdf_pages'])&tr.issue_pages())
        p=proposition(r);args=[p[x] for x in ('subject','predicate','object','scope')];cs={k:State(v) for k,v in p['conditions'].items()}
        self.assertEqual(tr.direct_relation(*args,cs,B)['state'],'PASS')
        self.assertEqual(tr.direct_relation(*args,cs,{'matched_blocks':B['matched_blocks'],'matched_assets':set()})['state'],'UNKNOWN')
    def test_no_source_no_inference(self):
        x=q('CAN có đặc điểm gì?', ['khung chuẩn và khung mở rộng','chưa xác định'])
        self.assertEqual(tr.probe(x,EMPTY,budget_ms=200)['status'],'abstain')
        with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'off'}):self.assertIsNone(tr.from_raw('raw',B,{}))
        self.assertIsNone(tr.from_raw('raw',B,{'method':'calculation'}))
    def test_assist_one_prompt(self):
        x=q('CAN có những đặc điểm nào?', ['khung chuẩn và khung mở rộng','địa chỉ đích cố định cho từng thông báo','tốc độ truyền thống nhất toàn mạng','giao thức lớp ứng dụng'],'multi_answer');calls=[]
        def original(q,context,cond):calls.append((q,context,cond));return context
        ns={'prompt_for':original};exec('def inputs(q,context,cond): return prompt_for(q,context,cond)',ns)
        with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'assist'}):
            self.assertTrue(tr.install_prompt_adapter(ns['inputs']))
            with tr.request_context(B),contextlib.redirect_stdout(io.StringIO()):
                with patch.object(tr,'probe',wraps=tr.probe) as p:
                    first=ns['inputs'](x,'base context','R1');second=ns['inputs'](x,'base context','R1');self.assertEqual(p.call_count,1)
            self.assertEqual(len(calls),2);self.assertEqual(first,second);self.assertIn('Bằng chứng bổ sung',first);self.assertLessEqual(len(first)-len('base context'),900)
            self.assertEqual(ns['inputs'](x,'base context','R1'),'base context')
            with tr.request_context(B),patch.object(tr,'probe',side_effect=RuntimeError('injected')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(ns['inputs'](x,'base context','R1'),'base context')
        with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'off'}):
            with tr.request_context(B):self.assertEqual(ns['inputs'](x,'base context','R1'),'base context')
    def test_service_isolation(self):
        from service import Service
        ai=types.SimpleNamespace(**{k:object() for k in ('model','encoder','builder','indexes','emb','processor')})
        r={'valid':True,'answer':'B','canonical_answer':'B','route':'R1','method':'primary'}
        raw='Câu 1. (Chọn 1 đáp án)\nCAN có những đặc điểm nào?\nA. khung chuẩn và khung mở rộng\nB. địa chỉ đích cố định cho từng thông báo'
        with patch.dict(os.environ,{'AI4I_FULLBOOK_MODE':'off','AI4I_V226_MODE':'off','AI4I_V226_TEXT_MODE':'off'}):
            svc=Service(ai);svc.fullbook_binding=B;svc.v226_text_ready=True
            with patch('sample_parser.checked_predict',return_value=r) as pred,patch('fullbook.bridge.shadow',return_value={}),contextlib.redirect_stdout(io.StringIO()):
                a=svc.solve(raw)
                with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'shadow'}):b=svc.solve(raw)
                with patch.dict(os.environ,{'AI4I_V226_TEXT_MODE':'assist'}):c=svc.solve(raw)
                self.assertEqual(pred.call_count,3)
            for z in (a,b,c):z.pop('seconds')
            self.assertEqual(a,b);self.assertEqual(a,c)
    def test_source_retrieval_sweep(self):
        rows=[r for r in records('relationships').values() if r['verification_status']=='reviewed_against_KB_transcription'];lat=[];hit=0;available=0
        for r in rows:
            stem=f"Nhận định nào về {r['subject']} trong {r['scope']} phù hợp?";op=str(r['object']);t=time.perf_counter();out=tr.retrieve(stem,op,B);lat.append((time.perf_counter()-t)*1000);available+=bool(out);hit+=any(x['id']==r['id'] for x in out)
        print('DEV2_SOURCE_SWEEP',json.dumps({'records':len(rows),'retrieved_target_top4':hit,'any_evidence':available,'p50_ms':round(statistics.median(lat),3),'p95_ms':round(sorted(lat)[int(.95*len(lat))-1],3),'scope':'source-led retrieval fixture, not independent QA accuracy'}))
        self.assertGreaterEqual(hit,45)

if __name__=='__main__':unittest.main(verbosity=2)
