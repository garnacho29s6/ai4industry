"""DEV2.6: pretrained NLI, strictly advisory; no baseline mutation or network inference."""
import hashlib,json,math,os,re,time
from pathlib import Path
from .text_reasoning import tokens
from ..bridge import blocks
MODEL_ID='MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7'
REVISION='f05319d93e3a4c88671083c13137726936be08a2'
LABELS={'entailment','neutral','contradiction'}
FILES=('config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spm.model','added_tokens.json','README.md')
THRESHOLD=.80

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def audit(path,budget):
    from safetensors import safe_open
    path=Path(path);m=json.loads((path/'snapshot_manifest.json').read_text())
    if m.get('model')!=MODEL_ID or m.get('revision')!=REVISION or set(m.get('files',{}))!=set(FILES):raise ValueError('NLI snapshot identity')
    for f,h in m['files'].items():
        if digest(path/f)!=h:raise ValueError('NLI snapshot checksum '+f)
    with safe_open(str(path/'model.safetensors'),framework='pt',device='cpu') as f:
        n=sum(math.prod(f.get_slice(k).get_shape()) for k in f.keys())
    total=budget.get('budgeted_elements');limit=budget.get('limit')
    if not budget.get('checkpoint_budget_pass') or type(total)is not int or type(limit)is not int or not 0<n<=600_000_000 or total+n>min(limit,7_000_000_000):raise ValueError('NLI parameter budget')
    return {'model':MODEL_ID,'revision':REVISION,'checkpoint_elements':n,'combined_elements':total+n,'limit':min(limit,7_000_000_000),'remaining':min(limit,7_000_000_000)-total-n}

class Verifier:
    def __init__(self,path,budget):
        import torch
        from transformers import AutoModelForSequenceClassification,AutoTokenizer
        self.audit=audit(path,budget)
        self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        self.model=AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
        self.labels={int(k):str(v).lower() for k,v in self.model.config.id2label.items()}
        if set(self.labels.values())!=LABELS or set(self.labels)!=set(range(3)):raise ValueError('NLI label mapping')
        self.audit['loaded_parameters']=sum(p.numel() for p in self.model.parameters())
        if self.audit['loaded_parameters']>self.audit['checkpoint_elements']:raise ValueError('NLI loaded parameter count')
        self.device='cuda' if torch.cuda.is_available() and torch.cuda.mem_get_info()[0]>2*1024**3 else 'cpu'
        if self.device=='cuda':self.model=self.model.to(device='cuda',dtype=torch.float16)
        self.audit['device']=self.device
    def score(self,pairs):
        import torch
        if not 1<=len(pairs)<=12:raise ValueError('NLI pair budget')
        left=[p[0] for p in pairs];right=[p[1] for p in pairs]
        lengths=self.tokenizer(left,right,padding=False,truncation=False)['input_ids']
        keep=[i for i,v in enumerate(lengths) if len(v)<=512];result=[None]*len(pairs)
        if not keep:return result
        encoded=self.tokenizer([left[i] for i in keep],[right[i] for i in keep],padding=True,truncation=False,return_tensors='pt')
        encoded={k:v.to(self.device) for k,v in encoded.items()}
        with torch.inference_mode():
            v=self.model(**encoded).logits.float().softmax(-1).cpu().tolist()
        for j,row in zip(keep,v):result[j]={self.labels[i]:p for i,p in enumerate(row)}
        return result

def capture(q,context,cond,ctx,report):
    if os.getenv('AI4I_V226_NLI','off')!='shadow' or q.get('question_type') not in ('multi_answer','true_false'):return
    item=({**q,'options':dict(q['options'])},context,report)
    old=ctx.get('nli_input')
    if old is None:ctx['nli_input']=item
    elif old!=item:ctx['nli_conflict']=True

def claims(stem,opts,kind):
    if len(stem)>1500 or not 2<=len(opts)<=6 or list(opts)!=list('ABCDEF'[:len(opts)]):return None
    if kind=='true_false':
        if len(opts)!=2 or {v.strip().casefold().rstrip('.') for v in opts.values()}!={'đúng','sai'} or '?' in stem:return None
        return {'statement':stem},False
    if kind!='multi_answer' or not re.search(r'\b(?:nhận định|phát biểu|mệnh đề)\b',stem,re.I):return None
    if re.search(r'\b(?:ngoại trừ|trừ|không phải|đúng nhất|sai nhất|ít nhất|nhiều nhất)\b',stem,re.I):return None
    negative=bool(re.search(r'\b(?:sai|không đúng|không chính xác)\b',stem,re.I))
    positive=bool(re.search(r'\bđúng\b',stem,re.I))
    if not (positive or negative) or (negative and positive and not re.search(r'không đúng',stem,re.I)):return None
    if len(set(opts.values()))!=len(opts) or any(len(v)<12 or len(v)>400 or re.search(r'\b(?:phương án|đáp án|cả [A-F]|tất cả)\b',v,re.I) for v in opts.values()):return None
    return opts,negative

def evidence_for(label,claim,stem,context,report,binding):
    # Prefer actual source-matched blocks, not JSON summaries; keep entire blocks.
    ids=set(report.get('checks',{}).get(label,{}).get('evidence_ids',[]))
    if label=='statement':ids=set().union(*(set(v.get('evidence_ids',[])) for v in report.get('checks',{}).values()))
    pool={}; query=tokens(stem+' '+claim)
    for r in report.get('evidence',[]):
        if r.get('id') not in ids or r.get('binding')!='runtime_block_match' or r.get('blocked') or r.get('source_issue'):continue
        for bid in r.get('source',{}).get('block_ids',[]):
            if bid not in binding.get('matched_blocks',()):continue
            b=blocks().get(bid,{});s=b.get('text','')
            if 30<=len(s)<=1000:pool[bid]=s
    if pool:
        return [(k,v) for k,v in sorted(pool.items(),key=lambda kv:(-len(tokens(kv[1])&query),kv[0]))[:2]]
    # Native RAG context fallback is diagnostic only, never certified evidence.
    parts=re.split(r'\n\s*\n|\n',context)
    pool={f'native_context_{i}':s.strip() for i,s in enumerate(parts) if 40<=len(s.strip())<=1000 and len(tokens(s)&query)>=2}
    return sorted(pool.items(),key=lambda kv:(-len(tokens(kv[1])&query),kv[0]))[:2]

def decide(scores):
    if not scores:return 'UNKNOWN'
    for p in scores:
        if set(p)!=LABELS or any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in p.values()) or abs(sum(p.values())-1)>1e-4:return 'UNKNOWN'
    ent=any(p['entailment']>=THRESHOLD for p in scores);con=any(p['contradiction']>=THRESHOLD for p in scores)
    return 'TRUE' if ent and not con else 'FALSE' if con and not ent else 'UNKNOWN'

def experiment(raw,baseline,ctx,verifier):
    if os.getenv('AI4I_V226_NLI','off')!='shadow':return None
    if not baseline.get('valid') or baseline.get('method')=='calculation' or baseline.get('visual_tokens') or baseline.get('image_assets') or (baseline.get('v29') or {}).get('rule'):return None
    if not ctx or ctx.get('nli_conflict') or not ctx.get('nli_input'):return None
    t=time.perf_counter();out={'status':'abstain','automatic_answer_allowed':False,'candidate':None,'threshold':THRESHOLD}
    try:
        if verifier is None:raise ValueError('NLI unavailable')
        from sample_parser import split_sample
        from canonical_v2253 import strip_metadata,layout
        from .choice_funnel import validate_candidate
        item=split_sample(raw)
        if not item:raise ValueError('parser')
        _,stem,opts=item;kind=item[0][1];q,context,report=ctx['nli_input']
        if q.get('description') or q.get('question_type')!=kind or q['options']!=opts or strip_metadata(q['question'],kind)!=layout(stem) or not isinstance(context,str) or len(context)>16000:raise ValueError('context mismatch')
        parsed=claims(stem,opts,kind)
        if parsed is None:raise ValueError('claim shape')
        hypotheses,negative=parsed;pairs=[];keys=[];src={}
        for label,claim in hypotheses.items():
            if ctx.get('expert_retrieval')=='section_v2':
                from .expert_evidence import retrieve,contextual_claim,with_reader_hint
                hits=retrieve(label,claim,stem,context,report,ctx['binding'])
                if ctx.get('reader_hints'):hits=with_reader_hint(label,hits,ctx['reader_hints'])
                hypothesis=contextual_claim(stem,claim,kind)
            else:
                hits=evidence_for(label,claim,stem,context,report,ctx['binding']);hypothesis=claim
            src[label]=[k for k,_ in hits]
            for k,premise in hits:pairs.append((premise,hypothesis));keys.append(label)
        if not pairs:raise ValueError('no evidence')
        values=verifier.score(pairs)
        if len(values)!=len(keys):raise ValueError('NLI batch length')
        states={k:decide([p for key,p in zip(keys,values) if key==k and p is not None]) for k in hypotheses}
        if ctx.get('expert_retrieval')=='section_v2':
            out.update(source_policy='shadow OCR passage candidates, not certified proof',reader_fused=bool(ctx.get('reader_hints')),skipped_overlength=sum(p is None for p in values),scored_pairs=sum(p is not None for p in values),premises=[{'label':k,'premise':p[0],'claim':p[1]} for k,p in zip(keys,pairs)])
        out.update(status='scored' if any(p is not None for p in values) else 'abstain',states=states,evidence=src,scores={k:[p for key,p in zip(keys,values) if key==k] for k in hypotheses},pairs=len(pairs),device=verifier.device)
        if 'UNKNOWN' not in states.values():
            if kind=='true_false':out['candidate']=states['statement']=='TRUE'
            else:
                selected=[k for k,v in states.items() if v==('FALSE' if negative else 'TRUE')]
                native=validate_candidate(selected,item,q)
                if native:out['candidate']=native[0]
    except Exception as e:out['reason']=type(e).__name__+': '+str(e)[:150]
    finally:out['latency_ms']=round((time.perf_counter()-t)*1000,3)
    return out
