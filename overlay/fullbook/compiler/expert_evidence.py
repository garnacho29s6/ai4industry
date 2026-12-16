"""DEV2.6.1 shadow-only section-aware passage retrieval and extractive hints.
No benchmark IDs, gold, answer labels or source block overrides in retrieval.
OCR paragraphs remain uncertified, and reader hints never constitute proof.
"""
import math,re
from collections import Counter
from functools import lru_cache
from .text_reasoning import tokens
from ..bridge import blocks

STOP=set('theo giáo trình nhận định phát biểu mệnh đề nào đúng sai những các về được có là một trong của cho với từ và không khi này đó bao nhiêu hãy chọn'.split())
def words(s):return set(tokens(s))-STOP
def heading(s):return re.sub(r'^\s*\d+(?:\.\d+)*\.?\s*','',s).strip()
def normalized(s):return ' '.join(re.findall(r'\w+',s.casefold()))
@lru_cache(maxsize=1)
def paragraph_index():
    docs={};df=Counter();headings={}
    for bid,b in blocks().items():
        text=b.get('text','');path=tuple(b.get('heading_path',()))
        if b.get('kind')!='paragraph' or not 40<=len(text)<=1500 or not path or not b.get('pdf_pages') or b.get('page_mapping_status') not in ('human_approved','ocr_page_corroborated','scan_page_confirmed') or b.get('source_issue') or b.get('blocked'):continue
        w=words(text);docs[bid]=(text,path,w);df.update(w)
        for i in range(2,len(path)+1):
            h=heading(path[i-1]);hw=words(h)
            if hw and len(h)>=3:headings[path[:i]]=h
    n=len(docs);idf={w:math.log(1+(n-f+.5)/(f+.5)) for w,f in df.items()}
    return docs,idf,headings

def scope_for(stem):
    _,_,heads=paragraph_index();s=' '+normalized(stem)+' '
    matches=[(len(normalized(h).split()),len(normalized(h)),p,h) for p,h in heads.items() if ' '+normalized(h)+' ' in s]
    if not matches:return None,None
    matches.sort(reverse=True);best=matches[0]
    if any(x[:2]==best[:2] and x[2]!=best[2] for x in matches[1:]):return None,None
    return best[2],best[3]

def retrieve(label,claim,stem,context,report,binding):
    from .neural_verifier import evidence_for
    docs,idf,_=paragraph_index();scope,_=scope_for(stem);cq=words(claim);sq=words(stem)
    def score(w,q):return sum(idf.get(x,1.) for x in w&q)
    ranked=[]
    for bid,(text,path,w) in docs.items():
        if scope and path[:len(scope)]!=scope:continue
        overlap=score(w,cq);stem_overlap=score(w,sq)
        if (not cq or overlap<=0) and not scope:continue
        if not scope and (len(w&cq)<2 or stem_overlap<=0):continue
        # Content words in the option dominate. Do not reward identical numeric values alone.
        ranked.append((overlap+.3*stem_overlap,bid,text))
    ranked.sort(key=lambda x:(-x[0],x[1]))
    hits=[(bid,text) for score,bid,text in ranked[:2] if score>0]
    old=evidence_for(label,claim,stem,context,report,binding)
    # Preserve legacy fallback when no relevant paragraph was located. No table gets silently converted into prose.
    return hits or old

def contextual_claim(stem,claim,kind):
    _,h=scope_for(stem)
    return f'Về {h}: {claim}' if h and kind!='true_false' and normalized(h) not in normalized(claim) else claim

def reader_hints(raw,ctx,reader):
    from sample_parser import split_sample
    from canonical_v2253 import strip_metadata,layout
    from .neural_verifier import claims
    import time
    t=time.perf_counter();out={'status':'abstain','automatic_answer_allowed':False,'candidate':None,'hints':{},'reader_calls':0}
    try:
        item=split_sample(raw)
        if not item:raise ValueError('parser')
        _,stem,opts=item;kind=item[0][1];q,context,report=ctx['nli_input']
        if q.get('description') or q.get('question_type')!=kind or q.get('options')!=opts or strip_metadata(q['question'],kind)!=layout(stem):raise ValueError('context mismatch')
        parsed=claims(stem,opts,kind)
        if parsed:hypotheses,_=parsed
        elif kind=='single_choice' and '?' in stem:hypotheses={'lookup':stem}
        else:raise ValueError('claim shape')
        for label,claim in hypotheses.items():
            hits=retrieve(label,claim,stem,context,report,ctx['binding']);query=stem if label=='lookup' else contextual_claim(stem,claim,kind)
            if not hits:continue
            try:
                out['reader_calls']+=1;pred=reader.score(query,[v for _,v in hits])
            except ValueError as e:
                out.setdefault('skipped',{})[label]=str(e)[:120];continue
            if len(pred)!=len(hits):raise ValueError('reader batch length')
            for (bid,txt),v in zip(hits,pred):
                if not v or v['null_margin']<=0:continue
                a,b=v['start'],v['end']
                if not 0<=a<b<=len(txt) or txt[a:b]!=v['span']:continue
                # Expand to complete sentence(s) around the span; preserve polarity and qualifiers.
                boundaries=[0]+[m.end() for m in re.finditer(r'[.!?](?=\s|$)',txt)]+[len(txt)]
                lo=max(i for i in boundaries if i<=a);hi=min(i for i in boundaries if i>=b)
                if hi<=lo or hi-lo>700:continue
                out['hints'].setdefault(label,[]).append({'source':bid,'span':v['span'],'start':lo,'end':hi,'text':txt[lo:hi],'null_margin':v['null_margin']})
        if out['hints']:out['status']='scored'
    except Exception as e:out['reason']=type(e).__name__+': '+str(e)[:150]
    out['latency_ms']=round((time.perf_counter()-t)*1000,3);return out

def with_reader_hint(label,hits,hints):
    # Keep the primary passage intact. Reader selects a secondary relevant source,
    # never deletes an opposing passage or supplies novel facts. Same source not double counted.
    hintmap={h['source']:h for h in hints.get(label,())}
    out=[]
    for bid,txt in hits:
        h=hintmap.get(bid)
        if h and 0<=h['start']<h['end']<=len(txt) and txt[h['start']:h['end']]==h['text']:
            # Only shorten the secondary passage. Primary passage remains complete.
            if out and len(h['text'])>=30:txt=h['text']
        out.append((bid,txt))
    return out
