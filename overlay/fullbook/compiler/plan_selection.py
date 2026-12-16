"""CPU enumerates bounded verbatim plans; Qwen selects one ID, not a JSON program.
All outputs are shadow-only. The validator's existing local scope limitations remain.
"""
import itertools,json,re,time,os,math
from .planner import FAMILIES,ROLES,EXTRA_ROLES,SPECS,EXTRA_TARGETS,TARGET_EXTRA,Proposal,Quotation,shortlist,validate,phrase
from .units import NUM,Q,parse

def plans_for(stem,ids,limit=3):
    # Last interrogative clause, preserving offsets and exact original text.
    if not stem.rstrip().endswith('?'):return []
    targets=[m.group().strip() for m in re.finditer(r'[^.;!?]+\?$',stem.rstrip())]
    if not targets:return []
    target=targets[0];a=stem.rfind(target);body=stem[:a];out=[]
    if len(body)>1500:return []
    for fid in ids:
        if fid not in FAMILIES:continue
        aliases=(*SPECS.get(fid,(None,None,(),()))[2],*EXTRA_TARGETS.get(fid,()),*TARGET_EXTRA.get(fid,()))
        if fid=='frame_plus_propagation':aliases+=('tổng thời gian đầu cuối','tổng độ trễ đầu cuối','từ phát bit đầu đến nhận bit cuối')
        if not phrase(target,aliases):continue
        choices=[]
        for role,sem in FAMILIES[fid][1].items():
            terms=sorted(set((*ROLES[role][1],*EXTRA_ROLES.get(role,()))),key=lambda v:(-len(v),v))
            alias='(?i:'+'|'.join(re.escape(v) for v in terms)+')'
            value=NUM+(r'(?:\s*%)?' if sem=='ratio' else '') if sem in ('count','ratio') else Q
            found={}
            for pattern in (r'(?<!\w)'+alias+r'\s*(?:=|:|(?i:là))?\s*(?P<q>'+value+r')(?!\w)',r'(?<!\w)(?P<q>'+value+r')\s+'+alias+r'(?!\w)'):
                for m in re.finditer(pattern,body):
                    try:parse(m['q'],sem)
                    except (ValueError,ArithmeticError):continue
                    q=m.group();found[(m.start(),m.end())]=Quotation(role=role,quote=q,quantity=m['q'])
            if not found or len(found)>3:break
            choices.append(list(found.values()))
        if len(choices)!=len(FAMILIES[fid][1]):continue
        if math.prod(map(len,choices))>24:continue
        for combo in itertools.product(*choices):
            p=Proposal(formula_id=fid,target_quote=target,slots=list(combo));out.append(p)
            if len(out)>limit:return [] # no silent truncation of ambiguous candidate set
    return out

def selection_prompt(stem,plans):
    return 'Chọn kế hoạch phù hợp với dữ kiện và yêu cầu của đề, không giải toán. Chỉ chọn một mã kế hoạch. Z nếu không có kế hoạch phù hợp.\nĐỀ: '+json.dumps(stem,ensure_ascii=False)+'\nKẾ HOẠCH: '+json.dumps({str(i+1):p.model_dump() for i,p in enumerate(plans)},ensure_ascii=False)+'\nMã:'

def resident_select(ai,prompt,labels):
    from .choice_funnel import ResidentScorer,Config
    scores,mass=ResidentScorer(ai,Config(max_calls=1,max_tokens=2048,budget_s=4.0),time.monotonic()+4.0)(prompt,labels)
    return scores

def experiment(raw,baseline,binding,ai=None,select=None):
    if os.getenv('AI4I_V226_COMPACT','off')!='select' or not baseline.get('valid') or baseline.get('method')=='calculation' or baseline.get('visual_tokens') or baseline.get('image_assets') or (baseline.get('v29') or {}).get('rule'):return None
    from sample_parser import split_sample
    from .runtime import probe
    item=split_sample(raw)
    if not item:return None
    kind,stem,opts=item
    if kind[1]!='single_choice' or len(stem)>1500 or not re.search(NUM,stem):return None
    cpu=probe({'question':stem,'question_type':kind[1],'options':opts},binding)
    if cpu.get('matching',{}).get('status')=='candidate':return None
    ids=tuple(x for x in shortlist(stem) if x in FAMILIES)
    if not ids:return None
    t=time.perf_counter();out={'status':'abstain','candidate':None,'automatic_answer_allowed':False,'extra_inference':0,'strategy':'cpu_plan_id_selection'}
    try:
        proposals=plans_for(stem,ids);out['proposed']=len(proposals)
        reports=[validate(stem,p,ids,opts) for p in proposals];out['plans']=reports
        valid=[(p,r) for p,r in zip(proposals,reports) if r.get('status')=='advisory' and r.get('matching',{}).get('status')=='candidate'];out['validated']=len(valid)
        if not valid:raise ValueError('no validated plan')
        # Unique candidate needs no redundant LLM call. If ambiguous, one ID-score forward.
        if len(valid)==1:chosen=0;out['selection']='unique_cpu'
        else:
            labels=[str(i+1) for i in range(len(valid))]+['Z'];out['extra_inference']=1
            scores=(select or (lambda p,l:resident_select(ai,p,l)))(selection_prompt(stem,[p for p,_ in valid]),labels)
            if set(scores)!=set(labels) or any(not math.isfinite(v) or not 0<=v<=1 for v in scores.values()) or abs(sum(scores.values())-1)>1e-4:raise ValueError('invalid selection scores')
            out['scores']=scores;rank=sorted(scores,key=scores.get,reverse=True);winner=rank[0]
            if winner=='Z' or scores[winner]<.60 or scores[winner]-scores[rank[1]]<.15:raise ValueError('uncertain selection')
            chosen=int(winner)-1;out['selection']='neural_id'
            if len({r['matching']['answer'] for _,r in valid})>1:raise ValueError('conflicting validated plans; no override')
        out.update(status='candidate',candidate=valid[chosen][1]['matching']['answer'],selected_formula=valid[chosen][0].formula_id)
    except Exception as e:out['reason']=type(e).__name__+': '+str(e)[:150]
    out['latency_ms']=round((time.perf_counter()-t)*1000,3);return out
