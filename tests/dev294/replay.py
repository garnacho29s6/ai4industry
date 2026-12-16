"""CPU-only replay of DEV2.9.3 pinned result archive; no model or package downloads."""
import argparse, hashlib,json,statistics,zipfile
from pathlib import Path
from planner import evaluate
from policies import MODES,policy
from fullbook.bridge import blocks,verify_bank
from fullbook.compiler.universal_reasoner import Engine
from linker import cards_for
from fullbook.compiler.adaptive_semantic import parse_intent
from sample_parser import split_sample

ROOT=Path(__file__).resolve().parents[2]
PRIOR_SHA='764039f7f96278bffade0836e5e1658a81d64144260c137c3839e9ea53f364a7'
SOURCE_SHA='506765fa6149b8ef42282583ca75e56887c563e0a9920b701444bc72f00fa9ad'

def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def read_cases():return json.loads((ROOT/'tests/v282_semantic_cases.json').read_text())+json.loads((ROOT/'tests/dev29/cases.json').read_text())

def load_saved(path,cases):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PRIOR_SHA:raise ValueError('unexpected DEV2.9.3 report bytes')
    with zipfile.ZipFile(path) as z:
        p=json.loads(z.read('protocol.json'));s=json.loads(z.read('summary.json'))
        if p['source_sha256']!=SOURCE_SHA or not s['experiment_complete'] or s['release_promotion'] is not False:raise ValueError('report provenance')
        for k in ('probe_sha256','new_cases_sha256'):
            f=ROOT/('tests/v282_semantic_cases.json' if k=='probe_sha256' else 'tests/dev29/cases.json')
            if hashlib.sha256(f.read_bytes()).hexdigest()!=p[k]:raise ValueError('case bytes changed')
        rows={}
        for m in ('lexical','bge','e5'):
            rr=[json.loads(l) for l in z.read(m+'/rows.jsonl').splitlines() if l.strip()]
            if len(rr)!=len(cases) or {r['id'] for r in rr}!={c['id'] for c in cases}:raise ValueError('incomplete replay')
            rows[m]={r['id']:r['report'] for r in rr}
        return rows

def metrics(cases,rows):
    groups={};bad=[];wronglinks=[];negative=[];errors=[];ranked=0;topk=[];pairs=[];disagreements=[]
    for c,r in zip(cases,rows):
        name=c['expected_selection'];g=groups.setdefault(name,{'count':0,'correct':0,'accepted':0,'correct_candidates':0,'replayed_groups':0})
        g['count']+=1;g['correct']+=r['candidate']==c['answer'];g['accepted']+=r['candidate'] is not None;g['correct_candidates']+=r['candidate'] is not None and r['candidate']==c['answer'];g['replayed_groups']+=r['replayed_rank_groups']
        if r.get('error') or r['automatic_answer_allowed'] is not False:errors.append(c['id'])
        if r['candidate'] is not None and r['candidate']!=c['answer']:bad.append(c['id'])
        sel=r.get('selected_interpretation',{});a=c.get('expected_attribute')
        if a and sel and any(p['attribute']!=a for p in sel.values()):wronglinks.append(c['id'])
        if name=='abstain' and (r['candidate'] is not None or any(v['accepted'] is not None for v in r['rankings'].values()) or sel):negative.append(c['id'])
        for v in r['rankings'].values():
            if 'shortlist' in v:
                pairs.append([len(v['shortlist']),len(v['e5']['ranking'])]);
                if a:topk.append(a in v['shortlist'])
                if v['top']!=v['full_bge_top']:disagreements.append(c['id'])
    return {'groups':groups,'wrong_candidates':bad,'wrong_links':wronglinks,'negative_accepts':negative,'errors':errors,'shortlist_gold_recall':{'hits':sum(topk),'count':len(topk)},'pair_counts':{'shortlist':sum(x[0] for x in pairs),'full':sum(x[1] for x in pairs)},'shortlist_top_drift':disagreements,'release_promotion':False}

def run(prior,out):
    out.mkdir(parents=True,exist_ok=True);cases=read_cases();saved=load_saved(prior,cases);verify_bank();E=Engine();B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()}
    summary={'scope':'post-hoc source-only CPU replay; frozen scores, no fresh GPU inference, no runtime binding or holdout','report_sha256':PRIOR_SHA,'cases':len(cases),'production_modified':False,'policies':{},'release_promotion':False}
    for mode in MODES:
        rr=[]
        for c in cases:
            old={k:saved[k][c['id']]['rankings'] for k in saved}
            r=evaluate(c['raw'],B,E,policy(mode,old),mode)
            # Verify unchanged baseline policy exactly reproduces stored answers and rankings.
            if mode in saved:
                before=saved[mode][c['id']]
                if r['candidate']!=before['candidate'] or {k:v['accepted'] for k,v in r['rankings'].items()}!={k:v['accepted'] for k,v in before['rankings'].items()}:raise ValueError('baseline replay disagreement: '+mode+' '+c['id'])
            rr.append(r)
        m=metrics(cases,rr);summary['policies'][mode]=m
        with (out/(mode+'.jsonl')).open('w') as f:
            for c,r in zip(cases,rr):f.write(json.dumps({'id':c['id'],'report':r},ensure_ascii=False)+'\n')
        print(mode,json.dumps(m,ensure_ascii=False),flush=True)
        if m['errors']:raise ValueError('replay errors: '+mode)
    dump(out/'summary.json',summary);return summary

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--prior',type=Path,required=True);a.add_argument('--out',type=Path,required=True);args=a.parse_args();run(args.prior,args.out)
