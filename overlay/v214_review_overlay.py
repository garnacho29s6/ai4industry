'''v2.10.4 formula-review overlay; separate variants, unchanged legacy runtime.'''
import sys,os,runpy,hashlib
from pathlib import Path
import v214_overlay as prev
import calc_formula_review as review
MODES={'v214_review_knowledge':'v214_knowledge','v214_review_speed':'v214_speed','v214_review_race':'v214_race','v214_review_shadow':'v214_knowledge'}
old_expansion=prev.expansion
def expansion(q):
 r=old_expansion(q)
 return review.candidate(q) if r['status']=='unsupported' else r
def install(mode):
 if mode not in MODES:return prev.install(mode)
 from ai4industry import engine
 if mode=='v214_review_shadow':
  def shadow(q):
   r=old_expansion(q)
   return {**r,'formula_review_shadow':review.candidate(q)} if r['status']=='unsupported' else r
  prev.expansion=shadow
 else:prev.expansion=expansion
 prev.install(MODES[mode]);init=engine.AI4Industry.__init__
 def identified(self,*a,**kw):
  init(self,*a,**kw);self.config={**self.config,'v214_review_experiment':{'mode':mode,'base':MODES[mode],'files':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in ('calc_formula_review.py','reviewed_formulas.json','formula_review_123.json','v214_review_overlay.py')}}}
 engine.AI4Industry.__init__=identified
if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'));install(os.environ.get('AI4I_V210_MODE','v214_review_knowledge'));sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]];runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
