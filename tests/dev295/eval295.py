"""Reproducible CPU-only evaluation. No encoder checkpoints, no FTReady, no holdout.
Challenge was frozen before planner implementation; same-author source-led test.
"""
import argparse,hashlib,json,statistics
from pathlib import Path
from decimal import Decimal,localcontext
from fullbook.bridge import blocks,verify_bank
from fullbook.compiler.universal_reasoner import Engine
from fullbook.compiler.units import base_unit
from sample_parser import split_sample
from generalized295 import evaluate,Catalogue
from replay import read_cases
from planner import evaluate as prior_evaluate
from policies import policy
ROOT=Path(__file__).resolve().parents[2]
CHALLENGE_SHA='f955f7fa387bb8dc577c3bcbdbbeed7bad3659d533d72fdebc4c0a5b0bd90986'

def read_challenge():
    p=ROOT/'tests/dev295/challenge.json'
    if hashlib.sha256(p.read_bytes()).hexdigest()!=CHALLENGE_SHA:raise ValueError('challenge bytes changed')
    return json.loads(p.read_bytes())

def write_json(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

def number(value):
    # All reviewed numeric groups used here have finite decimal denominators.
    with localcontext() as ctx:
        ctx.prec=60;d=Decimal(value.numerator)/Decimal(value.denominator)
        if value!=d:raise ValueError('nonterminating synthetic probe')
        return format(d,'f').rstrip('0').rstrip('.') if d!=d.to_integral_value() else str(int(d))

def display(value,dim):
    return number(value)+((' '+base_unit(dim)) if dim not in ('count','ratio') else '')

def sweep_cases(engine,inventory):
    """Record-led reachability, not a test of novel natural-language wording.
    Generate exactly one pair of provable/disjoint statements per complete group.
    All condition and scope tokens are copied explicitly from that group.
    """
    cases=[]
    for g in inventory['rows']:
        if not g['proof_group_ready']:continue
        key=(g['entity'],g['attribute'],g['scope']);rr=engine.kb.properties[key];r=rr[0]
        dim=g['dimensions'][0];v=r.quantity[1].value if r.relation=='range' else r.quantity.value
        p=g['attribute'];fmt=lambda x:display(x,dim)
        if r.relation=='range':ops=[f'không vượt quá {fmt(v)}',f'ít nhất {fmt(v+1)}']
        elif r.relation=='maximum':ops=[f'tối đa {fmt(v)}',f'tối đa {fmt(v+1)}']
        elif r.relation=='minimum':ops=[f'tối thiểu {fmt(v)}',f'tối thiểu {fmt(v+1)}']
        elif r.relation=='eq':ops=[f'bằng {fmt(v)}',f'bằng {fmt(v+1)}']
        elif r.relation=='ge':ops=[f'ít nhất {fmt(v)}',f'không vượt quá {fmt(v-1)}']
        else:raise ValueError('unsupported sweep relation: '+r.relation)
        # Use existing unambiguous Vietnamese alias for the comma-containing
        # condition, since the old question parser treats commas as separators.
        cond_surfaces={'as printed in textbook, polarity retained':'giữ nguyên cực tính như in trong giáo trình','—':'không có điều kiện bổ sung'}
        conditions=list(dict.fromkeys(([g['scope']] if g['scope'] else [])+[cond_surfaces.get(c,c) for c in r.conditions]))
        ctx='; '.join(conditions)
        raw=f'Câu 1. (Chọn 1 đáp án)\nTheo giáo trình, những nhận định nào ĐÚNG về {g["entity"]}'+(f' ({ctx})' if ctx else '')+'?\nA. '+p+' '+ops[0]+'\nB. '+p+' '+ops[1]
        cases.append(dict(id=f'sweep-{len(cases)+1:03d}',raw=raw,answer='A',expected_attributes=[p,p],record_ids=g['record_ids'],scope=g['scope'],group='source_sweep'))
    return cases

def attrs_correct(c,r):
    selected=r.get('selected_interpretation',{})
    expected=c.get('expected_attributes') or ([c['expected_attribute']]*len(selected) if c.get('expected_attribute') else None)
    return expected is None or r['candidate'] is None or [p['attribute'] for p in selected.values()]==expected

def records_correct(c,r):
    expected={x for x in c.get('record_ids',[]) if x}
    actual={p['id'] for rr in r.get('checks',{}).values() for p in rr.get('evidence',[])}
    return not expected or expected<=actual

def evaluate_set(cases,fn,path):
    results=[];g={};wrong=[];wronglinks=[];badproof=[];errors=[];lat=[]
    for c in cases:
        r=fn(c['raw']);group=c.get('group') or c.get('expected_selection','unknown');x=g.setdefault(group,{'count':0,'correct':0,'accepted':0,'correct_candidates':0})
        correct=r['candidate']==c['answer'];accepted=r['candidate'] is not None
        x['count']+=1;x['correct']+=int(correct);x['accepted']+=int(accepted);x['correct_candidates']+=int(correct and accepted)
        if accepted and not correct:wrong.append(c['id'])
        if accepted and not attrs_correct(c,r):wronglinks.append(c['id'])
        if accepted and not records_correct(c,r):badproof.append(c['id'])
        if r.get('error') or r.get('automatic_answer_allowed') is not False:errors.append(c['id'])
        if accepted:lat.append(r['latency_ms'])
        results.append({'id':c['id'],'expected':c['answer'],'correct':correct,'report':r})
    with path.open('w') as f:
        for row in results:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    return {'count':len(cases),'groups':g,'wrong_candidates':wrong,'wrong_links':wronglinks,'wrong_evidence':badproof,'errors':errors,'candidate_p50_ms':statistics.median(lat) if lat else None,'candidate_max_ms':max(lat) if lat else None}

def run(out):
    out.mkdir(parents=True,exist_ok=True);verify_bank();E=Engine();B={'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()};cat=Catalogue(E.kb)
    inv=cat.inventory(B);write_json(out/'inventory.json',inv)
    # Navigation cards deliberately do not expose any values or proof authorization.
    # All attributes inventoried, including blocked ones; source IDs only on ready groups.
    from fullbook.compiler import adaptive_semantic as base
    cards=[dict(entity=g['entity'],attribute=g['attribute'],scope=g['scope'],aliases=list(base.aliases(g['attribute'])),signature=g['signature'],proof_group_ready=g['proof_group_ready'],record_ids=g['record_ids'] if g['proof_group_ready'] else [],navigation_only=True,automatic_answer_allowed=False) for g in inv['rows']]
    write_json(out/'navigation_catalogue.json',cards)
    challenge=read_challenge();old=read_cases();sweep=sweep_cases(E,inv);write_json(out/'source_sweep_cases.json',sweep)
    f=lambda raw:evaluate(raw,B,E,cat);p=lambda raw:prior_evaluate(raw,B,E,policy('verified',{}),'verified')
    summary={'scope':'source-only CPU; simulated all-block binding; same-author preimplementation-locked challenge, not independent holdout','challenge_sha256':CHALLENGE_SHA,'inventory':{k:v for k,v in inv.items() if k!='rows'},'prior_challenge':evaluate_set(challenge,p,out/'prior_challenge.jsonl'),'generalized_challenge':evaluate_set(challenge,f,out/'generalized_challenge.jsonl'),'historical_58':evaluate_set(old,f,out/'historical58.jsonl'),'source_sweep':evaluate_set(sweep,f,out/'source_sweep.jsonl'),'gpu_inference':False,'production_modified':False,'release_promotion':False}
    reports=[summary[x] for x in ('generalized_challenge','historical_58','source_sweep')]
    summary['gate_pass']=all(not any(m[x] for x in ('wrong_candidates','wrong_links','wrong_evidence','errors')) and sum(g['correct'] for g in m['groups'].values())==m['count'] for m in reports)
    write_json(out/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2));return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.out)['gate_pass'] else 2)
