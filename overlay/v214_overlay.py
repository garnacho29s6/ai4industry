'''Independent knowledge expansion with unchanged v213/v212 inference. Install once per process.'''
import sys,os,runpy,hashlib
from pathlib import Path
import v213_overlay as prev
import v29_overlay as base
import knowledge_v214 as facts
import calc_v214 as calc
MODES={'v214_knowledge':'v212_speed','v214_speed':'v213_speed','v214_race':'v213_race','v214_shadow':'v212_speed'}
FILES=('knowledge_v214.py','calc_v214.py','facts_v214.json','v214_overlay.py')
def expansion(q):
 a=facts.candidate(q)
 if a['status']!='unsupported':return a
 return calc.candidate(q)
def install(mode):
 if mode not in MODES:return prev.install(mode)
 from ai4industry import engine
 prev.install(MODES[mode]);old=base.candidate
 def candidate(q,**kw):
  r=old(q,**kw)
  # v213 baseline does not activate its new grammar: knowledge-only explicitly preserves v212.
  if r['status']!='unsupported' or not kw.get('formula',True) or not kw.get('facts',True) or not kw.get('rules',True):return r
  x=expansion(q)
  return {**r,'v214_shadow':x} if mode=='v214_shadow' else x
 base.candidate=candidate
 init=engine.AI4Industry.__init__
 def identified(self,*a,**kw):
  init(self,*a,**kw);self.config={**self.config,'v214_experiment':{'mode':mode,'base':MODES[mode],'files':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in FILES}}}
 engine.AI4Industry.__init__=identified
if __name__=='__main__':
 root=Path.cwd();sys.path.insert(0,str(root));sys.path.insert(0,str(root/'benchmark'))
 install(os.environ.get('AI4I_V210_MODE','v214_knowledge'));sys.argv=[str(root/'benchmark/run_dev.py'),*sys.argv[1:]];runpy.run_path(str(root/'benchmark/run_dev.py'),run_name='__main__')
