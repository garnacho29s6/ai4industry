"""Isolated v2.10.1 overlay. Do not modify v2.9/v2.10 files or active runs."""
import os,sys,runpy
from pathlib import Path
import v210_overlay as old
import v29_overlay as v29
import calc_v211
MODES={'v211_knowledge':{'knowledge'},'v211_balanced':{'knowledge','budget','direct','early','consistency'},'v211_shadow':{'knowledge'}}

def combine(previous,q,mode,**kw):
 r=previous(q,**kw)
 if r['status']!='unsupported' or not kw.get('formula',True):return r
 new=calc_v211.candidate(q)
 if mode=='v211_shadow':return {**r,'v211_shadow':new}
 return new if new['status']!='unsupported' else r

def install(mode):
 if mode not in MODES:
  return old.install(mode)
 old.MODES[mode]=MODES[mode]
 old.FILES=old.FILES+('v211_overlay.py','calc_v211.py','advanced_formula_kb.json')
 old.install(mode)
 previous=v29.candidate
 def candidate(q,**kw):return combine(previous,q,mode,**kw)
 v29.candidate=candidate

if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
 install(os.environ.get('AI4I_V210_MODE','v211_knowledge'))
 sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]]
 runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
