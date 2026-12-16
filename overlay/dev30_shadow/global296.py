"""Global navigation index. No retrieval score, source status or graph neighbor grants proof."""
import hashlib,json,math,re,unicodedata,time
from collections import Counter,defaultdict
import numpy as np
from fullbook.bridge import blocks
from fullbook.compiler.contract import records
from .audit296 import KINDS,source_check
from fullbook.compiler.text_reasoning import issue_pages
from fullbook.compiler.adaptive_semantic import aliases

def flatten(x):
    if x is None:return ''
    if isinstance(x,dict):return ' '.join(flatten(v) for v in x.values())
    if isinstance(x,(list,tuple)):return ' '.join(flatten(v) for v in x)
    return str(x)
def clean(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def textparts(*p):return clean(' '.join(flatten(x) for x in p if x is not None))
def tokens(s):
    # Keep accent marks and preserve protocol/numeric tokens; no stemming or fuzzy equality.
    return re.findall(r'[^\W_]+(?:[-.][^\W_]+)*',clean(s).casefold(),re.UNICODE)
def card_text(kind,r):
    src=r.get('source',{});heads=src.get('heading_paths',[])
    if kind=='facts':return textparts('Thông số',r.get('entity'),r.get('attribute'),aliases(r['attribute']),r.get('scope'),r.get('conditions'),r.get('qualifier'),r.get('value'),r.get('unit'),heads)
    if kind=='relationships':return textparts('Quan hệ',r.get('subject'),r.get('predicate'),r.get('object'),r.get('scope'),r.get('conditions'),r.get('exceptions'),heads)
    if kind=='table_cells':return textparts('Bảng',r.get('entity'),r.get('attribute'),r.get('header'),r.get('row_context'),r.get('conditions'),r.get('value'),r.get('protocol_scope'))
    if kind=='formulas':
        fields=[(v.get('aliases_vi'),v.get('aliases_en'),v.get('name')) for v in r.get('inputs',{}).values()]
        return textparts('Công thức',r['id'].replace('_',' '),r.get('original_expression'),fields,r.get('applicability'),r.get('output'),heads)
    if kind=='constraints':return textparts('Điều kiện ràng buộc',r.get('entity','').replace('_',' '),r.get('attribute','').replace('_',' '),r.get('scope'),r.get('prerequisites'),r.get('exceptions'),heads)
    raise ValueError(kind)
def catalogue(audit_rows):
    by={(r['kind'],r['id']):r for r in audit_rows};out=[]
    for kind in KINDS:
        for rid,r in sorted(records(kind).items()):
            a=by[kind,rid];src=r.get('source',{});text=card_text(kind,r)
            out.append(dict(id=kind+':'+rid,kind=kind,record_id=rid,text=text,block_ids=src.get('block_ids',[]),pdf_pages=src.get('pdf_pages',[]),tier=a['tier'],offline_group_ready=a['offline_group_ready'],source_mapping_valid=a['source_mapping_valid'],navigation_only=True,automatic_answer_allowed=False))
    for bid,b in sorted(blocks().items()):
        pages=b.get('pdf_pages',[]);out.append(dict(id='source_blocks:'+bid,kind='source_blocks',record_id=bid,text=textparts(b.get('heading_path'),b.get('text','')),block_ids=[bid],pdf_pages=pages,tier='quarantine' if not pages or set(pages)&issue_pages() else 'review_required',offline_group_ready=False,source_mapping_valid=bool(pages),navigation_only=True,automatic_answer_allowed=False))
    assert len({r['id'] for r in out})==len(out)
    return out

def fingerprint(cards):return hashlib.sha256(json.dumps(cards,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
class Index:
    def __init__(self,cards):
        self.cards=cards;self.by={r['id']:i for i,r in enumerate(cards)};self.post=defaultdict(list);self.neighbors=defaultdict(list);length=[]
        for i,r in enumerate(cards):
            tf=Counter(tokens(r['text']));length.append(sum(tf.values()))
            for t,n in tf.items():self.post[t].append((i,n))
            if r['source_mapping_valid']:
                for b in set(r['block_ids']):self.neighbors[b].append(i)
        self.length=np.array(length,dtype=np.float64);self.avg=max(self.length.mean(),1);self.N=len(cards)
        # Precompute unchanged BM25 posting weights once per frozen corpus.
        self.weights={}
        for term,post in self.post.items():
            idf=math.log(1+(self.N-len(post)+.5)/(len(post)+.5))
            ix=np.fromiter((i for i,_ in post),dtype=np.intp,count=len(post))
            values=np.fromiter((idf*tf*2.2/(tf+1.2*(.25+.75*self.length[i]/self.avg)) for i,tf in post),dtype=np.float64,count=len(post))
            ix.flags.writeable=False;values.flags.writeable=False
            self.weights[term]=(ix,values)
    def lexical(self,q,k=50):
        score=np.zeros(self.N,dtype=np.float64)
        # Stable term order removes hash-seed dependence; unique posting indices.
        for term in sorted(set(tokens(q))):
            entry=self.weights.get(term)
            if entry is not None:
                ix,values=entry;score[ix]+=values
        return [(self.cards[i]['id'],float(score[i])) for i in np.argsort(-score,kind='stable')[:k] if score[i]>0]
    def dense(self,q,vectors,k=50):
        if vectors.shape!=(self.N,len(q)) or not np.isfinite(q).all() or not np.isfinite(vectors).all():raise ValueError('invalid embeddings')
        score=vectors@q
        return [(self.cards[i]['id'],float(score[i])) for i in np.argsort(-score,kind='stable')[:k]]
    def fusion(self,*ranks,k=24):
        score=defaultdict(float)
        for rank in ranks:
            seen=set()
            for j,(rid,_) in enumerate(rank):
                if rid not in self.by or rid in seen:raise ValueError('invalid rank')
                seen.add(rid);score[rid]+=1/(60+j+1)
        return sorted(score.items(),key=lambda a:(-a[1],a[0]))[:k]
    def expand(self,rank,lexical,k=24):
        # One-hop exact source-block links; reserve up to 4 slots, no inferred relations.
        seen={r for r,_ in rank};ls=dict(lexical);cand={}
        for rid,_ in rank[:3]:
            parent=self.cards[self.by[rid]]
            if not parent['source_mapping_valid']:continue
            for b in parent['block_ids']:
                for i in self.neighbors.get(b,[]):
                    row=self.cards[i];key=row['id']
                    if key not in seen and (key in ls or row['kind']=='source_blocks'):cand[key]=ls.get(key,0)
        extra=sorted(cand.items(),key=lambda x:(-x[1],x[0]))[:4]
        return rank[:max(0,k-len(extra))]+extra

def metrics(probes,rankings):
    by=defaultdict(list);suites=defaultdict(list)
    for p in probes:
        ids=[i for i,_ in rankings[p['id']]];gold=set(p['gold']);pos=[j+1 for j,r in enumerate(ids) if r in gold]
        by[p['id'][0]].append(min(pos,default=0));suites[p.get('suite','direct')].append(min(pos,default=0))
    def summarize(pos):return {'n':len(pos),'hit_at_1':sum(x==1 for x in pos),'hit_at_5':sum(0<x<=5 for x in pos),'hit_at_10':sum(0<x<=10 for x in pos),'hit_at_24':sum(0<x<=24 for x in pos),'mrr':sum(1/x for x in pos if x)/len(pos)}
    return {'all':summarize([v for vs in by.values() for v in vs]),'groups':{k:summarize(v) for k,v in by.items()},'suites':{k:summarize(v) for k,v in suites.items()}}
