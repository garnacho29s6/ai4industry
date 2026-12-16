"""QA host only: no gold labels in server or encoder inputs."""
import json,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PATHS=('overlay','tests/dev29','tests/dev294','tests/dev295','tests/dev296','tests/dev297','tests/dev298','tests/dev299','tests/dev299p','tools')
for x in PATHS:sys.path.insert(0,str(ROOT/x))
from audit296 import audit
from global296 import catalogue
from unified299p import UnifiedPlanner
from fixtures298 import fixtures as f298,raw as r298
from fixtures299p import fixtures as f299,raw as r299,tf
from language299p import EDGES
from eval295 import sweep_cases,read_challenge
from replay import read_cases
from fullbook.compiler.universal_reasoner import Engine
from sample_parser import split_sample
from dev30_shadow.integration import canonical

def baseline_cases():
    cs=json.loads((ROOT/'tests/v226_dev2_text_cases.json').read_text())+[json.loads(x) for x in (ROOT/'deploy_v226/regression22.jsonl').read_text().splitlines() if x.strip()]+json.loads((ROOT/'tests/v226_claim_cases.json').read_text())+json.loads((ROOT/'tests/v226_dev256_cases.json').read_text())
    assert len(cs)==54 and len({x['id'] for x in cs})==54
    return cs

def build():
    rows,_,_,inv,kb,b=audit();p=UnifiedPlanner(catalogue(rows));proof=[]
    def put(id,raw,answer,suite,records=None):
        (_,kind),stem,opts=split_sample(raw)
        proof.append(dict(id=id,raw=raw,answer=answer,kind=kind,suite=suite,records=records or []))
    for cs,fn,suite in ((f298(p.p.compiler.v),r298,'v298'),(f299(p.v),r299,'v299')):
        for c in cs:put(c['id'],fn(c),'A',suite,[c['record']])
    for i,e in enumerate(EDGES):
        put(f'logic-{i+1:02d}-pos',tf(e[0]),'A','logic');put(f'logic-{i+1:02d}-neg',tf('Không đúng rằng ('+e[0]+')'),'B','logic')
    for c in read_cases()+read_challenge()+sweep_cases(Engine(kb),inv):
        put('hist-'+c['id'],c['raw'],c['answer'],'historical',['facts:'+i for i in c.get('record_ids',[]) if i])
    assert len(proof)==362 and len({x['id'] for x in proof})==362
    # Prespecified evenly spaced representative subset of positive reachability cases.
    full=[]
    for suite,n in [('v298',10),('v299',8),('logic',6)]:
        cs=[c for c in proof if c['suite']==suite]
        full.extend(cs[i*len(cs)//n] for i in range(n))
    assert len(full)==24
    return baseline_cases(),proof,full

def gold(c):
    (_,kind),_,opts=split_sample(c['raw']) if split_sample(c['raw']) else ((None,c['kind']),None,'ABCDEF')
    value=c['answer']
    if value is None:return None
    # Compact keys are a host fixture convention, not a public API format.
    if kind=='multi_answer' and isinstance(value,str) and re.fullmatch(r'[A-D]{2,4}',value.strip().upper()):
        value=','.join(value.strip().upper())
    result=canonical(value,kind,opts)
    if result is None:raise ValueError(f"Invalid non-null gold for {c['id']}: {c['answer']!r}")
    return result

if __name__=='__main__':
    old,proof,full=build();print(json.dumps({'baseline':old,'proof':proof,'full':full},ensure_ascii=False))
