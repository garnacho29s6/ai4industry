"""DEV2.1 source-bound contrastive retrieval and typed execution.
No natural-language entailment claim; no model calls or automatic answer authority.
"""
import math,re,time,json
from functools import lru_cache
from collections import defaultdict
from . import text_reasoning as tr
from .constraints import State,all_of,any_of,negate
from .matching import verify_options
from ..bridge import norm,has

@lru_cache(maxsize=1)
def ranking_index():
    rows,postings,entities=tr.index()
    idf={t:math.log(1+(len(rows)-len(keys)+.5)/(len(keys)+.5)) for t,keys in postings.items()}
    return rows,postings,entities,idf

# Source-led aliases, not question/answer patterns. PDF p85, section 2.6.2.
# Match full phrases only: "bit chẵn lẻ" alone may refer to matrix parity.
ENTITY_ALIASES={
    'Parity một chiều': ('bit chẵn lẻ một chiều','bit parity một chiều','parity bit một chiều','parity đơn','single parity','one-dimensional parity'),
}

@lru_cache(maxsize=4096)
def _pattern(phrase,case_sensitive=False):
    return re.compile(r'(?<!\w)'+re.escape(phrase if case_sensitive else norm(phrase))+r'(?!\w)')

@lru_cache(maxsize=1)
def scope_index():
    """Precompute the exact existing eligibility relation at warmup.
    This is navigation only: source binding/review checks remain request-local.
    """
    rows,_,entities,_=ranking_index();tables,_,_=tr.navigation()
    out={e:set() for e in entities}
    for key,(r,_,ent) in rows.items():
        k=key[0]
        if k not in ('facts','relationships','table_cells') or (k=='relationships' and r.get('asset_id')):continue
        if k=='table_cells':
            heading=' '.join(' '.join(x) for x in r.get('protocol_scope',[]) if isinstance(x,list))
            caption=tables.get(r['table_id'],{}).get('caption') or ''
            h=norm(heading+' '+caption)
            for e in entities:
                if _pattern(e).search(h) or e in r.get('entity',[]):out[e].add(key)
        elif isinstance(ent,str):
            n=norm(ent);p=_pattern(ent)
            for e in entities:
                if ent==e or _pattern(e).search(n) or p.search(norm(e)):out[e].add(key)
    # Warm regexes, including aliases; no request data cached across calls.
    for e in entities:
        _pattern(e);_pattern(e,True)
        for a in ENTITY_ALIASES.get(e,()):_pattern(a)
    return {e:frozenset(v) for e,v in out.items()}

def _mentions(s,entities):
    # Acronyms should not be inferred from ordinary lowercase words.
    n=norm(s)
    found=[e for e in entities if (_pattern(e,True).search(s) if len(e)<=3 and e.isupper() else _pattern(e).search(n))]
    found.extend(e for e in entities if e not in found and any(_pattern(a).search(n) for a in ENTITY_ALIASES.get(e,())))
    # Prefer the more specific entity when a nested one also matches.
    return {e for e in found if not any(e!=f and _pattern(e).search(norm(f)) for f in found)}

def _eligible(item):
    if item['blocked'] or item['source_issue'] or item['binding']=='handoff_only_unbound':return False
    kind=item['kind'];status=item['review_status']
    if kind=='relationships':return not item['data'].get('asset_id') and status=='reviewed_against_KB_transcription'
    if kind=='facts':return status in ('visual_semantic_match','source_scoped_typed_reference')
    if kind=='table_cells':return status in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed')
    return False

def retrieve_options(stem,opts,binding,kind,deadline,limit=4):
    rows,postings,entities,idf=ranking_index(); tables,_,_=tr.navigation(); scoped=scope_index()
    st=tr.tokens(stem); anchors=_mentions(stem,entities)
    refs=set(re.findall(r'\bbảng\s+(\d+\.\d+)\b',norm(stem)))
    tids={k for k,t in tables.items() if t.get('number') in refs or has(norm(stem),k)}
    if refs and not tids:return {},{}
    if re.search(r'\bhình\s+\d|quan sát hình|dạng sóng|mũi tên|sơ đồ',norm(stem)):return {},{}
    queries={'A': ''} if kind=='true_false' else opts
    ot={k:tr.tokens(v) for k,v in queries.items()}; count=defaultdict(int)
    for ts in ot.values():
        for t in ts:count[t]+=1
    results={};pool={}
    for label,value in queries.items():
        if time.monotonic()>deadline:return {},{}
        mentions=anchors or _mentions(value,entities)
        if not mentions and not tids:results[label]=[];continue
        opt=ot[label]
        # Expand a recognized scoped alias into its canonical entity for retrieval.
        # Expansion is navigation only and cannot authorize a claim or answer.
        expanded=tr.tokens(' '.join(e for e in mentions if e in ENTITY_ALIASES))
        query=st|opt|expanded
        keys=set().union(*(postings.get(t,set()) for t in query)); ranks=[]
        if not tids:keys.intersection_update(set().union(*(scoped[e] for e in mentions)))
        for i,key in enumerate(keys):
            if i%64==0 and time.monotonic()>deadline:return {},{}
            k,rid=key;r,ts,ent=rows[key]
            if k not in ('facts','relationships','table_cells'):continue
            if tids:
                if k=='table_cells' and r.get('table_id') not in tids:continue
                if k=='facts' and (r.get('table_cell') or {}).get('table_id') not in tids:continue
                if k=='relationships' and not refs.intersection(re.findall(r'\bbảng\s+(\d+\.\d+)\b',norm(r.get('scope') or ''))):continue
            if k=='relationships' and r.get('asset_id'):continue
            # Explicit table queries retain the original matching semantics.
            # For implicit scopes the warm index has already applied the same filter.
            if tids and k!='table_cells' and not any(ent==e or (isinstance(ent,str) and (has(norm(ent),e) or has(norm(e),ent))) for e in mentions):continue
            if len(query&ts)<2:continue
            # IDF-weighted evidence with shared stem and discriminative option terms.
            # Ranking is relevance only; negative words are preserved in original record.
            a=sum(idf[t] for t in sorted((st|expanded)&ts)); b=sum(idf[t]/count[t] for t in sorted(opt&ts))
            score=(a+2*b)/(1+.015*len(ts)) + (4 if ent in mentions else 0)+(3 if k=='relationships' else 0)+(5 if tids else 0)
            ranks.append((-score,key))
        hits=[];seen=set()
        for neg,(k,rid) in sorted(ranks):
            if time.monotonic()>deadline:return {},{}
            item=tr._compact(k,rows[(k,rid)][0],binding,round(-neg,6))
            if not _eligible(item):continue
            sig=(k,tr.text(item['data']))
            if sig in seen:continue
            seen.add(sig);hits.append(item)
            if len(hits)>=limit:break
        results[label]=hits
        for rank,x in enumerate(hits):
            z=pool.setdefault(x['id'],{'item':x,'ranks':{},'score':0.0})
            z['ranks'][label]=rank;z['score']+=1/(10+rank)
            if x['score']>z['item']['score']:z['item']=x
    if kind=='true_false':results={k:results.get('A',[]) for k in opts}
    # Coverage-aware deterministic ordering, independent of A/B/C/D order.
    selected=[];covered=set();remaining=list(pool.values())
    while remaining:
        best=min(remaining,key=lambda z:(-sum(1/(1+r) for k,r in z['ranks'].items() if k not in covered),-round(z['score'],12),-z['item']['score'],z['item']['id']))
        remaining.remove(best);covered.update(k for k,r in best['ranks'].items() if r<=1)
        selected.append({**best['item'],'coverage_count':len(best['ranks']),'packet_rank':len(selected)})
    return results,{x['id']:x for x in selected}

def claim(expr,binding,depth=0):
    """Typed logic only. Caller's scope/conditions must already be verified.
    No transitive graph traversal or closed-world complement inference.
    """
    unknown={'state':'UNKNOWN','evidence':[]}
    if depth>4 or not isinstance(expr,dict):return unknown
    op=expr.get('op')
    if op=='edge' and set(expr)=={'op','id','scope','conditions'}:
        r=tr.records('relationships').get(expr['id']) if isinstance(expr['id'],str) else None
        cs=expr['conditions']
        if not r or r.get('asset_id') or not isinstance(expr['scope'],str) or not isinstance(cs,dict) or any(v not in ('PASS','FAIL','UNKNOWN') for v in cs.values()):return unknown
        return tr.direct_relation(r['subject'],r['predicate'],r['object'],expr['scope'],{k:State(v) for k,v in cs.items()},binding)
    if op=='not' and set(expr)=={'op','arg'}:
        a=claim(expr['arg'],binding,depth+1);return {'state':negate(State(a['state'])).value,'evidence':a['evidence']}
    if op in ('and','or') and set(expr)=={'op','args'} and isinstance(expr['args'],list) and 2<=len(expr['args'])<=4:
        args=[claim(a,binding,depth+1) for a in expr['args']];fn=all_of if op=='and' else any_of
        return {'state':fn(State(a['state']) for a in args).value,'evidence':sorted({e for a in args for e in a['evidence']})}
    return unknown

def check_options(expressions,kind,binding,select_false=False):
    if not isinstance(expressions,dict) or not 2<=len(expressions)<=6:return {'candidate':None,'checks':{}}
    if kind=='true_false' and (list(expressions)!=['A','B'] or expressions['B']!={'op':'not','arg':expressions['A']} or select_false):return {'candidate':None,'checks':{}}
    checks={k:claim(v,binding) for k,v in expressions.items()}
    states={k:negate(State(v['state'])) if select_false else State(v['state']) for k,v in checks.items()}
    return {'candidate':verify_options(states,kind),'checks':checks,'selection_states':{k:v.value for k,v in states.items()},'automatic_answer_allowed':False}

def table_lookup(table_id,row,column,header,row_context,binding):
    """Require coordinates AND exact expected context; no guessed header or row."""
    a=tr.exact_cell(table_id,row,column,binding)
    e=a.get('evidence',{});d=e.get('data',{})
    if a['state']!='PASS' or e.get('source_issue') or not isinstance(header,str) or not isinstance(row_context,list) or d.get('header')!=header or d.get('row_context')!=row_context:return {'state':'UNKNOWN','automatic_answer_allowed':False}
    return {'state':'PASS','value':d['value'],'conditions':d['conditions'],'scope':d['protocol_scope'],'evidence':e,'automatic_answer_allowed':False}
