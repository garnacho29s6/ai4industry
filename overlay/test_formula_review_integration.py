import unittest, subprocess, sys
from pathlib import Path
SCRIPT='''import sys
import v214_review_overlay as o
import v29_overlay as base
from test_v214 import q
mode=sys.argv[1];o.install(mode)
a=base.candidate(q('Mã FT2 có 9 byte dữ liệu. Tổng số bit của bức điện là bao nhiêu?',['72 bit','80 bit','88 bit','96 bit']),formula=True,facts=True,rules=True)
if mode.endswith('shadow'):
 assert a['status']=='unsupported' and a['formula_review_shadow']['answer']=='B',a
else:
 assert a['status']=='solved' and a['answer']=='B' and a['rule']=='verified_v214_formula_review',a
b=base.candidate(q('Mã FT2 có 16 byte dữ liệu. Tổng số bit của bức điện là bao nhiêu?',['128','136','144','152']),formula=True,facts=True,rules=True)
assert b['status']!='solved',b
c=base.candidate(q('Mô hình ISO/OSI có mấy lớp?',['5','7','3','9']),formula=True,facts=True,rules=True)
assert c['answer']=='B',c
'''
class T(unittest.TestCase):
 def test_knowledge(self):subprocess.run([sys.executable,'-c',SCRIPT,'v214_review_knowledge'],check=True)
 def test_speed(self):subprocess.run([sys.executable,'-c',SCRIPT,'v214_review_speed'],check=True)
 def test_race(self):subprocess.run([sys.executable,'-c',SCRIPT,'v214_review_race'],check=True)
 def test_shadow(self):subprocess.run([sys.executable,'-c',SCRIPT,'v214_review_shadow'],check=True)
if __name__=='__main__':unittest.main()
