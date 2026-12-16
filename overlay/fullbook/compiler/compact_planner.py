"""DEV2.5 bounded multi-proposal shadow planner. No model-generated proof is authorized."""
import json,os,re,time
from .planner import FAMILIES, shortlist, make_prompt, decode, validate, generate_with_resident
from .units import NUM

def parse_proposals(text):
    if not isinstance(text,str) or len(text)>10000:raise ValueError('plan output budget')
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    raw=json.loads(text,object_pairs_hook=unique)
    if not isinstance(raw,list) or not 1<=len(raw)<=3:raise ValueError('one to three plans')
    return [decode(json.dumps(p,ensure_ascii=False)) for p in raw]

def plan_prompt(stem,ids):
    return make_prompt(stem,ids).replace('Chọn đúng một formula_id trong danh sách. Trả duy nhất JSON:', 'Đề xuất từ một đến ba phương án trích xuất khác nhau, không bịa khi chỉ có một. Trả duy nhất một JSON array gồm 1–3 object có schema:')+'\nKết quả phải là mảng JSON [ {...} ]; nếu không đủ dữ kiện trả mảng chứa một object unknown. Không thêm giải thích.'

def evaluate_proposals(stem,opts,ids,plans):
    reports=[validate(stem,p,ids,opts) for p in plans]
    candidates=[x for x in reports if x.get('status')=='advisory' and x.get('matching',{}).get('status')=='candidate']
    answers={x['matching']['answer'] for x in candidates}
    # Agreement is not an independent proof. Do not override any answer.
    result={'status':'candidate' if len(answers)==1 else 'abstain','candidate':next(iter(answers)) if len(answers)==1 else None,'plans':reports,'validated':len(candidates),'automatic_answer_allowed':False}
    if len(answers)>1:result['reason']='conflicting validated proposals'
    elif not answers:result['reason']='no validated proposal'
    return result

def experiment(raw,baseline,binding,ai=None,generate=None):
    if os.getenv('AI4I_V226_COMPACT','off')!='shadow' or not baseline.get('valid') or baseline.get('method')=='calculation' or baseline.get('visual_tokens') or baseline.get('image_assets') or (baseline.get('v29') or {}).get('rule'):return None
    from sample_parser import split_sample
    item=split_sample(raw)
    if not item:return None
    kind,stem,opts=item
    if kind[1]!='single_choice' or len(stem)>1500 or not re.search(NUM,stem):return None
    # Guard mode makes runtime.from_raw() return None; probe explicitly, read-only.
    from .runtime import probe
    cpu=probe({'question':stem,'question_type':kind[1],'options':opts},binding)
    if cpu.get('matching',{}).get('status')=='candidate':return None
    ids=tuple(x for x in shortlist(stem) if x in FAMILIES)
    if not ids:return None
    t=time.perf_counter();out={'status':'abstain','candidate':None,'extra_inference':0,'automatic_answer_allowed':False}
    try:
        out['extra_inference']=1
        text=(generate or (lambda p:generate_with_resident(ai,p)))(plan_prompt(stem,ids))
        out.update(evaluate_proposals(stem,opts,ids,parse_proposals(text)))
    except Exception as e:out['reason']=type(e).__name__+': '+str(e)[:150]
    finally:out['latency_ms']=round((time.perf_counter()-t)*1000,3)
    return out
