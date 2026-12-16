import json,unittest
from fullbook.bridge import blocks
from fullbook.compiler.universal_reasoner import Engine
from sample_parser import split_sample
from generalized295 import evaluate,Catalogue
from eval295 import read_challenge,sweep_cases,attrs_correct,records_correct,read_cases
E=Engine();B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()};CAT=Catalogue(E.kb);INV=CAT.inventory(B)
C=read_challenge();POS=[c for c in C if c['answer'] is not None];NEG=[c for c in C if c['answer'] is None]

def run(raw,binding=B,budget=1):return evaluate(raw,binding,E,CAT,budget)
def render(stem,opts,kind='single_choice'):
    title={'single_choice':'Chọn 1 đáp án','multi_answer':'Chọn nhiều đáp án'}[kind]
    return f'Câu 1. ({title})\n{stem}\n'+'\n'.join(f'{chr(65+i)}. {v}' for i,v in enumerate(opts))

class Tests(unittest.TestCase):
    def assert_advisory(self,r):
        self.assertFalse(r['automatic_answer_allowed']);self.assertFalse(r['live_inference']);self.assertEqual(r['model_calls'],0);self.assertNotIn('error',r)
    def test_frozen_challenge_and_old(self):
        self.assertEqual(len(C),48);self.assertEqual(len(POS),24);self.assertEqual(len(NEG),24)
        for c in read_cases()+C:
            r=run(c['raw']);self.assert_advisory(r);self.assertEqual(r['candidate'],c['answer'],(c['id'],r));self.assertTrue(attrs_correct(c,r));self.assertTrue(records_correct(c,r) if r['candidate'] else True)
    def test_complete_catalogue_and_source_sweep(self):
        self.assertEqual(INV['groups'],len(E.kb.properties));self.assertEqual(INV['mapped_attributes'],25);self.assertEqual(INV['ready_groups'],39);self.assertEqual(INV['ready_records'],41);self.assertEqual(INV['ready_attributes'],23)
        for c in sweep_cases(E,INV):
            r=run(c['raw']);self.assert_advisory(r);self.assertEqual(r['candidate'],'A',(c['id'],r));self.assertTrue(attrs_correct(c,r));self.assertTrue(records_correct(c,r));self.assertTrue(all(p['scope']==c['scope'] for p in r['selected_interpretation'].values()))
        self.assertEqual(len(sweep_cases(E,INV)),39)
    def test_permutation_and_polarity(self):
        n=0
        for c in POS:
            (_,kind),stem,opts=split_sample(c['raw']);old=list(opts);values=list(opts.values());perm=old[::-1];mapper={x:chr(65+i) for i,x in enumerate(perm)}
            a=c['answer'];expect=sorted(mapper[k] for k in a) if isinstance(a,list) else mapper[a]
            r=run(render(stem,values[::-1],kind));self.assert_advisory(r);self.assertEqual(r['candidate'],expect,(c['id'],r));n+=1
            # Flip polarity only if SC with exactly two complete options. MA and
            # 3-option SC have different cardinality; don't force complements.
            if kind=='single_choice' and len(opts)==2:
                other=next(k for k in old if k!=a);neg=stem.replace('ĐÚNG','SAI') if 'ĐÚNG' in stem else stem.replace('SAI','ĐÚNG')
                for values2,ex in ((values,other),(values[::-1],mapper[other])):
                    r=run(render(neg,values2,kind));self.assert_advisory(r);self.assertEqual(r['candidate'],ex,(c['id'],r));n+=1
        print('GKP_PERMUTATION_POLARITY',n)
    def test_source_removal_and_unknown_context(self):
        n=0
        for c in POS:
            r=run(c['raw']);source_ids={bid for rr in r['checks'].values() for p in rr['evidence'] for bid in p['source']['block_ids']}
            self.assertTrue(source_ids)
            for bid in source_ids:
                b={'matched_blocks':B['matched_blocks']-{bid},'matched_assets':frozenset()};res=run(c['raw'],b);self.assert_advisory(res);self.assertIsNone(res['candidate'],(c['id'],bid,res));n+=1
            for raw,budget in ((c['raw'].replace(')?','; điều kiện chưa xác minh)?'),1),(c['raw'],0)):
                res=run(raw,budget=budget);self.assert_advisory(res);self.assertIsNone(res['candidate'],(c['id'],res));n+=1
        print('GKP_BINDING_CONTEXT_BUDGET',n)
    def test_negative_permutations(self):
        for c in NEG:
            (_,kind),stem,opts=split_sample(c['raw']);r=run(render(stem,list(opts.values())[::-1],kind));self.assert_advisory(r);self.assertIsNone(r['candidate'],(c['id'],r))
    def test_semantic_and_numeric_firewall(self):
        from generalized295 import scoped
        import time
        links,_=scoped(E,CAT,'RS-232','Hiệu điện thế ngõ ra khi hở mạch',('không có điều kiện bổ sung','giữ nguyên cực tính như in trong giáo trình'),B,time.monotonic()+1)
        self.assertEqual(links[0][0],'Điện áp đầu ra hở mạch')
        r=run(POS[0]['raw'].replace('25 V','25 Ω'));self.assertIsNone(r['candidate']);self.assertEqual(r['link_audit']['hiệu điện thế ngõ ra khi hở mạch']['selected'][0],links[0][0]);self.assertIn('dimension',r['reason'])
        for raw in (POS[8]['raw'].replace('bằng 4','bằng -4'),POS[8]['raw'].replace('bằng 4','bằng 1,5'),POS[18]['raw'].replace('29 bit','29,5 bit'),POS[0]['raw'].replace('25 V','25 V hoặc 50 V'),POS[0]['raw'].replace('25 V','50 V'),POS[0]['raw'].replace('Theo giáo trình','Theo hình'),POS[0]['raw'].replace('B.','D.')):
            r=run(raw);self.assertIsNone(r['candidate'],r)
        # Malformed parser input is a rejected input, not a candidate.
        self.assertIsNone(run(POS[0]['raw'].replace('Chọn 1 đáp án','Đúng/sai'))['candidate'])
    def test_incomplete_group_not_promoted(self):
        for g in INV['rows']:
            if g['attribute'] in ('Điện áp chế độ chung $V_{CM}$','Điện áp chế độ chung đầu ra $V_{OC}$') and g['eligible_typed_count']:
                self.assertFalse(g['proof_group_ready']);self.assertIn('incomplete_typed_group',g['reasons'])
        raw='Câu 1. (Chọn 1 đáp án)\nTheo giáo trình, những nhận định nào ĐÚNG về RS-485 (không có điều kiện bổ sung; giữ nguyên cực tính như in trong giáo trình)?\nA. Điện áp chế độ chung $V_{CM}$ tối đa 12 V\nB. Điện áp chế độ chung $V_{CM}$ tối đa 13 V'
        self.assertIsNone(run(raw)['candidate'])
    def test_no_value_based_scope_selection(self):
        # Both CAN scopes exist. A number matching one is not a scope cue.
        raw=POS[18]['raw'].replace('khung mở rộng; ','')
        self.assertIsNone(run(raw)['candidate']);self.assertIsNone(run(raw.replace('29 bit','11 bit'))['candidate'])
        # The same distinction matters for 500 vs 1500 kbit/s.
        raw=POS[20]['raw'];r=run(raw);self.assertEqual(r['candidate'],'B');self.assertTrue(all(p['scope'].endswith('1500 kbit/s') for p in r['selected_interpretation'].values()))
        # At 500 kbit/s, new propositions distinguish the actual scope.
        r=run(raw.replace('1500 kbit/s','500 kbit/s').replace('ít nhất 300 m','ít nhất 401 m').replace('200 m','400 m'));self.assertEqual(r['candidate'],'B');self.assertTrue(all(p['scope'].endswith('500 kbit/s') for p in r['selected_interpretation'].values()))
if __name__=='__main__':unittest.main(verbosity=2)
