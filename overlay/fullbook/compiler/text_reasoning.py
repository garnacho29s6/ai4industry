"""DEV2 evidence retrieval and optional single-pass context assistance. No model call or answer override.
Lexical relevance is not logical entailment. Unresolved scope/conditions stay UNKNOWN.
"""
import re,time,json,os,inspect,functools
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from collections import defaultdict
import networkx as nx
from .contract import verify,records
from ..bridge import norm,has,source_state,load,blocks
from .constraints import State

STOP=set('là của có được trong cho với các một và hay nào gì về theo khi thì trên từ như này đó không đúng sai hãy chọn những thuộc'.split())
def tokens(s):return frozenset(re.findall(r'[\w]+',norm(s)))-STOP

def text(v):return v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,sort_keys=True)

@lru_cache(maxsize=1)
def index():
    verify(); rows={}; postings=defaultdict(set); entities=set()
    for kind in ('facts','relationships','table_cells','diagram_assets','constraints'):
        for key,r in records(kind).items():
            if kind=='facts': fields=('entity','attribute','value','scope','qualifier','conditions'); ent=r.get('entity')
            elif kind=='relationships': fields=('subject','predicate','object','scope','conditions');ent=r.get('subject')
            elif kind=='table_cells':fields=('entity','attribute','header','row_context','value','conditions');ent=None
            elif kind=='diagram_assets':fields=('title','asset_id','kind');ent=None
            else:fields=('entity','attribute','scope','value');ent=None
            ts=tokens(' '.join(text(r.get(k,'')) for k in fields)); rk=(kind,key)
            rows[rk]=(r,ts,ent)
            if isinstance(ent,str) and len(ent)>=2:entities.add(ent)
            for t in ts:postings[t].add(rk)
    return rows,postings,tuple(sorted(entities,key=lambda x:(-len(x),x)))

@lru_cache(maxsize=1)
def navigation():
    tables={r['id']:r for r in load('table_inventory.json')}
    return tables,{r['id']:r for r in records('diagram_assets').values()},frozenset(load('v226/activation_policy.json')['table_review_flags'])

@lru_cache(maxsize=1)
def relationship_index():
    graph=nx.MultiDiGraph()
    for r in records('relationships').values():
        graph.add_edge(text(r['subject']),text(r['object']),key=r['id'],record=r)
    return graph

@lru_cache(maxsize=1)
def issue_pages():
    return frozenset(p for x in load('v226/activation_policy.json')['source_issues'] for p in x.get('pdf_pages',[]))

def warmup():
    rows,_,_=index();navigation();relationship_index();issue_pages()
    from .text_semantic import ranking_index,scope_index
    ranking_index();scope_index()
    if os.getenv('AI4I_V226_CLAIM_MODE','off') in ('guard','shadow'):
        from .text_claims import index as claim_index
        claim_index()
    if os.getenv('AI4I_V226_SEMANTIC_CLAIM','off')=='guard':
        from .semantic_claim import reviewed_index
        reviewed_index()
    return {'indexed':len(rows),'counts':{k:len(records(k)) for k in ('facts','relationships','table_cells','diagram_assets','constraints')}}

def _compact(kind,r,binding,score):
    source=r.get('source',{}); flags=navigation()[2]
    cell=r.get('table_cell') or {}; cellid=f"{cell.get('table_id')}:{cell.get('row_index_0based')}:{cell.get('column_index_0based')}"
    status=r.get('verification_status',r.get('review_status','unknown'))
    conflict=bool(r.get('contradiction')) or r['id'] in flags or cellid in flags or status in ('printed_conflict','unreadable_glyph','inherited_source_conflict_review')
    bound=source_state(source,binding)
    if r.get('asset_id') and r['asset_id'] not in binding.get('matched_assets',()):bound='handoff_only_unbound'
    if kind=='table_cells' and (r.get('value') is None or not str(r['value']).strip()):conflict=True
    fields={'facts':('entity','attribute','value','unit','qualifier','scope','conditions'), 'relationships':('subject','predicate','object','polarity','scope','conditions','exceptions','asset_id','evidence_region'), 'table_cells':('table_id','row','column','value','header','row_context','conditions','protocol_scope'), 'diagram_assets':('asset_id','title','kind','relationship_ids'), 'constraints':('entity','attribute','scope','operator','value','prerequisites','exceptions')}[kind]
    return {'id':r['id'],'kind':kind,'score':score,'source':{k:source[k] for k in ('block_ids','pdf_pages','asset_id') if k in source},'binding':bound,'review_status':status,'blocked':conflict,'source_issue':bool(set(source.get('pdf_pages',[]))&issue_pages()),'data':{k:r.get(k) for k in fields},'automatic_answer_allowed':False}

def retrieve(stem,option,binding,limit=4,deadline=None):
    rows,postings,entities=index(); a=tokens(stem);b=tokens(option); q=a|b
    if not q:return []
    # Entity mentions from the whole question are navigation only, never scope proof.
    query=norm(stem+' '+option)
    mentions={e for e in entities if has(query,e)}
    tables,diagrams,_=navigation()
    numbers=set(re.findall(r'\bbảng\s+(\d+\.\d+)\b',query))
    fig_numbers=set(re.findall(r'\bhình\s+(\d+\.\d+)\b',query))
    assets={k for k in diagrams if has(query,k) or (k.startswith('fig_') and k[4:].replace('_','.') in fig_numbers)}
    table_ids={k for k,t in tables.items() if has(query,k) or t.get('number') in numbers}
    # For a question explicitly naming a table or figure, do not fuse unrelated tables/figures.
    # Otherwise table rows require an exact named entity/heading match, not merely word overlap.
    if not mentions and not table_ids and not assets:return []
    keys=set().union(*(postings.get(t,set()) for t in q)); scored=[]
    for i,key in enumerate(keys):
        if i%64==0 and deadline is not None and time.monotonic()>deadline:return []
        kind=key[0];r,ts,ent=rows[key]; common=ts&q
        if len(common)<2:continue
        if isinstance(ent,str) and ent in entities and mentions and ent not in mentions and not (kind=='relationships' and r.get('asset_id') in assets):continue
        if kind=='table_cells':
            if table_ids:
                if r['table_id'] not in table_ids:continue
            else:
                heading=' '.join(' '.join(x) for x in r.get('protocol_scope',[]) if isinstance(x,list))
                caption=tables.get(r['table_id'],{}).get('caption') or ''
                if not mentions or not any(has(norm(heading+' '+caption),e) or e in r.get('entity',[]) for e in mentions):continue
        if kind=='diagram_assets' and r.get('asset_id') not in assets:continue
        if kind=='relationships' and r.get('asset_id') and r['asset_id'] not in assets:continue
        if kind=='constraints':
            # Formula-domain predicates need structured slots; not general prose evidence.
            if r.get('kind')!='technical_comparison' or not mentions or r.get('entity') not in mentions:continue
        score=2*len(ts&b)+len(ts&a)+ (4 if ent in mentions else 0) + (5 if kind=='relationships' and ent in mentions else 0) + (4 if kind=='table_cells' and r['table_id'] in table_ids else 0) + (4 if r.get('asset_id') in assets else 0)
        if score>=3:scored.append((-score,key))
    out=[];seen=set()
    for neg,(kind,key) in sorted(scored):
        r=rows[(kind,key)][0]; item=_compact(kind,r,binding,-neg)
        if item['binding']=='handoff_only_unbound' or item['blocked']:continue
        # Dedup by semantic record, not by page alone: distinct claims on same page matter.
        sig=(kind,text(item['data']))
        if sig in seen:continue
        seen.add(sig);out.append(item)
        if len(out)>=limit:break
    return out

def direct_relation(subject,predicate,obj,scope,condition_states,binding):
    """Exact structured edge check only. No inverse, transitive, or lexical proof.
    PASS/FAIL describes the *stored predicate*, never a reinterpreted natural-language claim.
    Negative-relation predicates such as excludes are not double-negated.
    """
    hits=[];conflict=False
    for item in relationship_index().get_edge_data(text(subject),text(obj),default={}).values():
        r=item['record']
        if r['subject']!=subject or r['predicate']!=predicate or r['object']!=obj or r['scope']!=scope:continue
        if r.get('contradiction') or r['verification_status']=='inherited_source_conflict_review' or set(r['source'].get('pdf_pages',[]))&issue_pages():conflict=True;continue
        if r['verification_status'] not in ('reviewed_against_KB_transcription','visual_page_reviewed'):continue
        if source_state(r['source'],binding)=='handoff_only_unbound':continue
        if r.get('asset_id') and r['asset_id'] not in binding['matched_assets']:continue
        if any(condition_states.get(c)!=State.PASS for c in r.get('conditions',[])):continue
        if any(condition_states.get(c)!=State.FAIL for c in r.get('exceptions',[])):continue
        hits.append(r['id'])
    return {'state':State.PASS.value if hits and not conflict else State.UNKNOWN.value,'evidence':hits,'automatic_answer_allowed':False}

def exact_cell(table_id,row,column,binding):
    if type(row) is not int or type(column) is not int or min(row,column)<0:return {'state':'UNKNOWN','reason':'invalid coordinates'}
    r=records('table_cells').get(f'{table_id}:{row}:{column}')
    if not r:return {'state':'UNKNOWN','reason':'missing coordinate'}
    item=_compact('table_cells',r,binding,0)
    good=r.get('review_status') in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed')
    return {'state':'PASS' if good and not item['blocked'] and item['binding']!='handoff_only_unbound' else 'UNKNOWN','evidence':item,'automatic_answer_allowed':False}

def typed_options(propositions,question_type,binding):
    # Only caller-supplied, source-bound typed assertions. No parsing of model guesses as truth.
    from .matching import verify_options
    from .constraints import negate
    states={};evidence={}
    if question_type=='true_false':
        if list(propositions)!=['A','B']:raise ValueError('TF labels')
        a,b=propositions['A'],propositions['B']
        if not isinstance(a,dict) or not isinstance(b,dict) or {k:v for k,v in a.items() if k!='negated'}!={k:v for k,v in b.items() if k!='negated'} or a.get('negated')==b.get('negated'):raise ValueError('TF must represent complementary propositions')
    for label,p in propositions.items():
        if not isinstance(p,dict) or set(p)!={'subject','predicate','object','scope','conditions','negated'} or type(p['negated']) is not bool or not isinstance(p['conditions'],dict):raise ValueError('invalid proposition')
        if any(v not in ('PASS','FAIL','UNKNOWN') for v in p['conditions'].values()):raise ValueError('invalid condition state')
        r=direct_relation(p['subject'],p['predicate'],p['object'],p['scope'],{k:State(v) for k,v in p['conditions'].items()},binding)
        st=State(r['state']);states[label]=negate(st) if p['negated'] else st;evidence[label]=r['evidence']
    return {'candidate':verify_options(states,question_type),'checks':{k:v.value for k,v in states.items()},'evidence':evidence,'automatic_answer_allowed':False}

def probe(q,binding,budget_ms=100):
    start=time.monotonic();deadline=start+min(max(budget_ms,1),200)/1000;out={'status':'abstain','automatic_answer_allowed':False,'extra_inference':0}
    if not binding:return {**out,'reason':'no source binding'}
    stem=q.get('question','');opts=q.get('options',{});kind=q.get('question_type')
    if kind not in ('single_choice','multi_answer','true_false') or not isinstance(stem,str) or len(stem)>1500 or not isinstance(opts,dict) or not 2<=len(opts)<=6 or list(opts)!=list('ABCDEF'[:len(opts)]) or any(not isinstance(v,str) or len(v)>600 for v in opts.values()):return {**out,'reason':'unsupported shape'}
    if os.getenv('AI4I_V226_TEXT_RANK','contrastive')=='contrastive':
        from .text_semantic import retrieve_options
        hits,pool=retrieve_options(stem,opts,binding,kind,deadline)
        if time.monotonic()>deadline:return {**out,'ranker':'contrastive','reason':'budget exceeded','latency_ms':round((time.monotonic()-start)*1000,3)}
        checks={k:{'state':'UNKNOWN','evidence_ids':[x['id'] for x in hits.get(k,[])]} for k in opts}
        return {**out,'status':'evidence' if pool else 'abstain','checks':checks,'evidence':list(pool.values()),'candidate':None,'ranker':'contrastive','latency_ms':round((time.monotonic()-start)*1000,3)}
    checks={};pool={}
    tf_evidence=retrieve(stem,'',binding,deadline=deadline) if kind=='true_false' else None
    for label,value in opts.items():
        # For TF the statement is the stem; labels are not propositions.
        evidence=tf_evidence if tf_evidence is not None else retrieve(stem,value,binding,deadline=deadline)
        checks[label]={'state':'UNKNOWN','evidence_ids':[x['id'] for x in evidence]}
        for item in evidence:
            if item['id'] not in pool or item['score']>pool[item['id']]['score']:pool[item['id']]=item
        if time.monotonic()>deadline:return {**out,'reason':'budget exceeded','latency_ms':round((time.monotonic()-start)*1000,3)}
    return {**out,'status':'evidence' if pool else 'abstain','checks':checks,'evidence':sorted(pool.values(),key=lambda x:(-x['score'],x['id'])),'candidate':None,'latency_ms':round((time.monotonic()-start)*1000,3)}

def from_raw(raw,binding,baseline):
    if os.getenv('AI4I_V226_TEXT_MODE','off')!='shadow' or not binding or len(raw)>4096 or baseline.get('method')=='calculation':return None
    from sample_parser import split_sample
    q=split_sample(raw)
    if q is None:return None
    kind,stem,opts=q
    return probe({'question':stem,'question_type':kind[1],'options':opts},binding)


# Experiment only. A context packet is not an answer, and lexical ranking is not a proof.
# Request-local reuse avoids repeated retrieval during existing retries; no cross-request cache.
_REQUEST=ContextVar('v226_text_request',default=None)

@contextmanager
def request_context(binding):
    t=_REQUEST.set({'binding':binding,'cache':{},'printed':False})
    try:yield
    finally:_REQUEST.reset(t)

def _source_detail(r):
    """Reviewed paragraph detail for an established relation; no option labels or answers.
    Keep exact-count error detection distinct from the worst-case Hamming guarantee.
    The source block must already be bound by the normal runtime evidence gate.
    """
    if (r['id']!='edge_rule_009' or r['binding']!='runtime_block_match'
            or r['source'].get('block_ids')!=['b00441'] or r['source'].get('pdf_pages')!=[85]):
        return {}
    b=blocks().get('b00441',{})
    if b.get('pdf_pages')!=[85]:return {}
    sentences=re.split(r'(?<=\.)\s+',b.get('text',''))
    if len(sentences)<4:return {}
    return {'source_block':'b00441','source_excerpt':' '.join(sentences[:4]),
            'reading_note':'Phân biệt đúng k bit bị đảo (k lẻ phát hiện) với bảo đảm mọi lỗi tới k bit (HD−1=1).'}

def context_packet(report,context,limit_chars=900,max_records=4):
    if report.get('status')!='evidence' or not isinstance(context,str) or len(context)>16000:return ''
    prefix='\n\nBằng chứng bổ sung từ giáo trình (chỉ tham khảo; kiểm tra điều kiện, phạm vi; thiếu bằng chứng không đồng nghĩa sai):\n'
    selected=[];seen=set();used=len(prefix)
    # Sort by label-independent score; permutation of options cannot change evidence order.
    for r in sorted(report['evidence'],key=lambda x:(x.get('packet_rank',999),-x['score'],x['id'])):
        kind=r['kind'];d=r['data']
        if r['blocked'] or r['source_issue'] or r['binding']=='handoff_only_unbound':continue
        # Avoid uncertain visual geometry and unverified claims in the neural context.
        if kind=='relationships' and (d.get('asset_id') or r['review_status']!='reviewed_against_KB_transcription'):continue
        if kind=='facts' and r['review_status'] not in ('visual_semantic_match','source_scoped_typed_reference'):continue
        if kind=='table_cells' and r['review_status'] not in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed'):continue
        if kind not in ('relationships','facts','table_cells'):continue
        if kind=='table_cells':
            # Preserve full row/column coordinates and conditions, never truncate a qualifier.
            d={k:d[k] for k in ('table_id','row','column','header','value','row_context','conditions','protocol_scope')}
        obj={'source_pdf_pages':r['source'].get('pdf_pages',[]),'record':r['id'],'data':{k:v for k,v in d.items() if v is not None and v!=[]}}
        if report.get('ranker')=='contrastive':obj.update(_source_detail(r))
        line=json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n'
        if len(line)>limit_chars-used:continue
        if r['id'] in context or norm(line) in norm(context):continue
        sig=text(d)
        if sig in seen:continue
        selected.append(line);seen.add(sig);used+=len(line)
        if len(selected)>=max_records:break
    return prefix+''.join(selected) if selected else ''

def install_prompt_adapter(inputs):
    """Opt-in compatible prompt hook, installed before legacy prompt clones are created.
    Unknown runtime shape -> disabled. Original prompt template and inference count unchanged.
    """
    if os.getenv('AI4I_V226_TEXT_MODE','off')!='assist':return False
    glob=getattr(inputs,'__globals__',{});old=glob.get('prompt_for')
    if old is None or 'prompt_for' not in getattr(getattr(inputs,'__code__',None),'co_names',()):return False
    if getattr(old,'_v226_text_assist',False):return True
    if len(inspect.signature(old).parameters)!=3:return False
    @functools.wraps(old)
    def wrapped(q,context,cond):
        ctx=_REQUEST.get()
        if os.getenv('AI4I_V226_TEXT_MODE','off')!='assist' or ctx is None or not ctx['binding'] or not isinstance(context,str) or not isinstance(q,dict) or q.get('description'):
            return old(q,context,cond)
        packet=''
        try:
            from canonical_v2253 import strip_metadata
            clean={**q,'question':strip_metadata(q['question'],q['question_type'])}
            # No visual reference augmentation: keep native vision decisions unchanged.
            if re.search(r'(?:hình\s+\d|dạng sóng|quan sát hình|mũi tên|sơ đồ)',norm(clean['question'])):raise ValueError('visual input')
            key=json.dumps([clean['question'],clean['question_type'],clean.get('options')],ensure_ascii=False,sort_keys=True)
            if key not in ctx['cache']:ctx['cache'][key]=probe(clean,ctx['binding'])
            report=ctx['cache'][key];packet=context_packet(report,context);proof=None
            if os.getenv('AI4I_V226_TEXT_PROOF','off') in ('advisory','guard') and cond=='OWC' and 'b00441' in packet:
                from .text_parity_proof import advisory
                proof_packet,proof=advisory(clean,ctx['binding'])
                if proof and len(proof_packet)<=900:
                    # Replace the prose packet with a compact, source-bound per-option proof.
                    packet=proof_packet
                    print('V226_TEXT_PROOF_ADVISORY',json.dumps(proof,ensure_ascii=False),flush=True)
            if not ctx['printed']:
                print('V226_TEXT_ASSIST',json.dumps({'status':report['status'],'packet_chars':len(packet),'records':len(report.get('evidence',[])),'ranker':report.get('ranker','legacy'),'option_evidence':{k:v['evidence_ids'] for k,v in report.get('checks',{}).items()},'packet_record_ids':([proof['record']] if proof else [json.loads(line)['record'] for line in packet.splitlines() if line.startswith('{')]),'packet_source_blocks':([proof['source_block']] if proof else [json.loads(line)['source_block'] for line in packet.splitlines() if line.startswith('{') and 'source_block' in json.loads(line)]),'proof_advisory':bool(proof),'reason':report.get('reason'),'extra_inference':0,'latency_ms':report.get('latency_ms')},ensure_ascii=False),flush=True);ctx['printed']=True
        except Exception as exc:
            print('V226_TEXT_ASSIST_ERROR',type(exc).__name__,flush=True);packet=''
        if os.getenv("AI4I_V226_NLI","off")=="shadow" and "report" in locals():
            try:
                from .neural_verifier import capture as nli_capture
                nli_capture(q,context,cond,ctx,report)
            except Exception as exc:print("V226_NLI_CAPTURE_ERROR",type(exc).__name__,flush=True)
        if os.getenv("AI4I_V226_EXPERTS","off")=="capture" and "report" in locals():
            try:
                from .all_experts import capture as expert_capture
                expert_capture(q,context,ctx,report)
            except Exception as exc:print("V226_EXPERT_CAPTURE_ERROR",type(exc).__name__,flush=True)
        if os.getenv("AI4I_V226_CHOICE","off") != "off":
            from .choice_funnel import capture
            capture(q,context+packet,cond,ctx)
        return old(q,context+packet,cond)
    wrapped._v226_text_assist=True;glob['prompt_for']=wrapped
    return True
