import sys,unittest
from pathlib import Path
from cases30 import canonical,gold
from run_dev30_gpu import compare,display_canonical

class ScoreContract(unittest.TestCase):
    def row(self,answer,truth,valid=True,kind='Đúng/sai',expected=True):
        c={'id':'fixture','raw':f'Câu 1. ({kind})\nMệnh đề kiểm tra.\nA. Đúng\nB. Sai','answer':expected}
        return compare(c,{'candidate':None},{'answer':answer,'canonical_answer':truth,'valid':valid},canonical,gold)
    def test_short_true(self):self.assertTrue(self.row('Đ',True)['baseline_correct'])
    def test_short_false(self):self.assertTrue(self.row('S',False,expected=False)['baseline_correct'])
    def test_conflict(self):self.assertFalse(self.row('Đ',False)['baseline_valid'])
    def test_invalid_flag(self):self.assertFalse(self.row('Đ',True,False)['baseline_valid'])
    def test_wrong_answer(self):
        r=self.row('Đ',True,expected=False);self.assertTrue(r['baseline_valid']);self.assertFalse(r['baseline_correct'])
    def test_not_sc(self):self.assertIsNone(display_canonical('S','single_choice',{'A':'Đúng','B':'Sai'},canonical))
    def test_not_reversed(self):self.assertIsNone(display_canonical('Đ','true_false',{'A':'Sai','B':'Đúng'},canonical))
    def test_full_aliases(self):self.assertTrue(self.row('Đúng',True)['baseline_correct']);self.assertTrue(self.row('B',False,expected=False)['baseline_correct'])
    def test_bad_strings(self):
        for v in ('S.','Đ/S','unknown',''):self.assertFalse(self.row(v,True)['baseline_valid'])
    def test_multi(self):self.assertEqual(display_canonical('B,A','multi_answer',{'A':'1','B':'2'},canonical),'AB')
if __name__=='__main__':unittest.main(verbosity=2)
