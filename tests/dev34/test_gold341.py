import unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in ('overlay','tests/dev30','tests/dev31','tools'):sys.path.insert(0,str(ROOT/p))
from cases30 import build,gold,canonical
from cases34 import build_dev
from test_dev31 import raw,tf
class GoldTests(unittest.TestCase):
    def test_frozen_dev_keys(self):self.assertEqual([gold(c) for c in build_dev()][6:8],['BD','BC'])
    def test_compact_and_delimited(self):
        q=raw('Chọn',['a','b','c','d'],'multi_answer')
        for key in ('BD','DB','B,D',['B','D']):self.assertEqual(gold(dict(id='test',raw=q,answer=key)),'BD')
    def test_invalid_nonnull(self):
        q=raw('Chọn',['a','b','c','d'],'multi_answer')
        for key in ('BB','BE','B','bogus',''):
            with self.assertRaises(ValueError):gold(dict(id='test',raw=q,answer=key))
    def test_unsupported_label(self):
        with self.assertRaises(ValueError):gold(dict(id='test',raw=raw('Chọn',['a','b'],'multi_answer'),answer='BD'))
    def test_abstain(self):self.assertIsNone(gold(dict(id='test',raw=tf('Mệnh đề'),answer=None)))
    def test_runtime_parser_unchanged(self):self.assertIsNone(canonical('BD','multi_answer',{'A':'a','B':'b','C':'c','D':'d'}))
    def test_all_fixtures(self):
        old,proof,full=build();self.assertTrue(all(gold(c) is not None for c in old+full+build_dev()));self.assertEqual(sum(gold(c) is None for c in proof),44)
if __name__=='__main__':unittest.main(verbosity=2)
