"""DEV2.8 bounded neural semantic parsing + conditional evidence grounding.
Advisory only. No new facts, no model-supplied conditions/values, no answer override.
One resident-Qwen finite-ID scoring call at most; optional Vi-MRC reader.
"""
import itertools,json,math,re,time
from dataclasses import dataclass
from .universal_reasoner import Engine,ALIASES,REL,textclean
from .universal_ir import Quantity,NumericClaim
from .constraints import State,negate
from .matching import verify_options
from .universal_knowledge import eligible
from ..bridge import blocks,norm
from .text_reasoning import issue_pages
from .expert_evidence import contextual_claim
from .semantic_linking import link_kind,selection_prompt,ambiguous_property
from .semantic_evidence import route as graph_route

# Language-only translations. No protocol-specific numerical facts or answer IDs.
# Explicit context fragments must match these, or the literal source scope/condition.
CONTEXT={
 'không có điều kiện bổ sung':('—',),
 'giữ nguyên cực tính như in trong giáo trình':('as printed in textbook, polarity retained',),
 'CAN cổ điển':('classical_can',),
 'chỉ xét trường định danh':('identifier_only',),
 'chỉ xét trường dữ liệu':('data_field_only',),
 'khung chuẩn':('scope:standard frame',),
 'khung mở rộng':('scope:extended frame',),
 'khung dữ liệu':('scope:data frame',),
 'đầu thu':('scope:receiver','receiver_common_mode'),
 'điện áp chế độ chung đầu thu':('scope:receiver','receiver_common_mode'),
 'một đoạn mạng':('single_segment','scope:segment'),
 'tổng tải đầu thu':('total_receiver_load',),
 'chỉ xét CRC của RTU':('rtu_crc','scope:CRC'),
 'LRC đã giải mã':('decoded_lrc','scope:LRC'),
 'byte dữ liệu đã mã hóa':('encoded_data_byte','scope:encoded byte'),
 'chỉ xét dữ liệu người dùng':('user_data_only','scope:user data'),
 'khung theo giáo trình':('book_frame',),
 'mạng theo giáo trình':('book_interbus','scope:network'),
 'cáp đôi xoắn RS-485':('twisted_pair_rs485','scope:twisted pair'),
 '500 kbit/s':('rate_500_kbit_s','scope:500 kbit/s'),
 'khoảng giữa các thiết bị':('scope:twisted pair',),
 'điều kiện kết thúc bus':('termination_required','scope:terminated bus'),
 'điện trở mỗi đầu':('per_end_resistance',),
 'bus tuyến tính':('linear_bus',),
 'mạng Ethernet cổ điển không gắn thẻ':('classic_untagged','scope:Classic untagged Ethernet MAC'),
 'chỉ xét tải người dùng':('user_payload_only',),
 'chỉ xét trường dữ liệu và PAD':('data_plus_pad',),
 'khung MAC không tính preamble và SFD':('mac_without_preamble_sfd',),
 'khung riêng lẻ':('individual_frame',),
 'lời gọi master':('scope:master call',),
 'lời đáp slave':('scope:slave reply',),
 'AS-i theo giáo trình':('book_asi',),
 'chỉ xét lớp 2':('layer2_payload','scope:L2 frame'),
 'theo bảng loại cáp':('book_table_cable_type',),
 'đúng loại cáp':('matching_cable_type',),
 'cáp phù hợp':('appropriate_cable',),
 'theo bảng 4.1':('book_table_4_1',),
 'DeviceNet theo giáo trình':('book_devicenet','scope:DeviceNet CAN frame'),
}
# Additional surface forms, not source quantities. Used for exact attribute linking.
EXTRA={
 'can identifier width':('độ dài định danh','độ rộng định danh','số bit định danh'),
 'frame length':('số bit của khung','độ dài khung','chiều dài khung'),
 'stations per segment':('số trạm mỗi đoạn','số trạm trên một đoạn'),
 'total unit load':('tổng tải đơn vị','tổng tải đầu thu'),
 'termination count':('số điện trở kết thúc',),
 'station count':('số trạm','số lượng trạm'),
 'ascii characters per byte':('số ký tự ASCII trên mỗi byte',),
 'data plus pad length':('độ dài dữ liệu và PAD',),
 'l2 payload':('độ dài dữ liệu lớp 2',),
}
INTENTS=(
 re.compile(r'(?:theo giáo trình,? )?(?:những |các )?(?:nhận định|phát biểu|mệnh đề) nào (?:sau đây )?(đúng|sai|không đúng) về ([^()?]+?)(?: \(([^()]+)\))?\?',re.I),
 re.compile(r'(?:theo giáo trình,? )?với ([^(),?]+?) \(([^()]+)\), (?:những |các )?(?:nhận định|phát biểu|mệnh đề) nào (?:sau đây )?(đúng|sai|không đúng)\?',re.I),
)
STOP=set('của các một những là trong trên cho với và về thuộc tính giá trị có số độ chiều lượng trường'.split())
def nk(s):return norm(s)
def tokens(s):return set(re.findall(r'\w+',nk(s)))-STOP
def aliases(attr):return (attr,*ALIASES.get(nk(attr),()),*EXTRA.get(nk(attr),()))
def parse_intent(stem,kb):
    s=textclean(stem);m=INTENTS[0].fullmatch(s)
    if m:pol,name,ctx=m.groups()
    else:
        m=INTENTS[1].fullmatch(s)
        if not m:return None
        name,ctx,pol=m.groups()
    entity=kb.entity(name)
    if not entity:return None
    fragments=tuple(x.strip() for x in re.split(r'[;,]',ctx or '') if x.strip())
    if len(fragments)>8 or any(len(x)>150 for x in fragments):return None
    return entity,pol.casefold()!='đúng',fragments

def context_for(rows,scope,frags):
    """Explicit condition fragments only. No negation guessed, no default scope."""
    if not rows:return None
    if any(r.exceptions for r in rows):return None
    cond=set().union(*(set(r.conditions) for r in rows))
    matched=set();scope_matched=scope is None;used=[]
    for frag in frags:
        # Do not accept a partial condition fragment from an unrelated record.
        hits=[c for c in cond if nk(c)==nk(frag)]
        tags=next((v for k,v in CONTEXT.items() if nk(k)==nk(frag)),())
        # A rate or cable type is a qualifier, not a source value.
        rate=re.fullmatch(r'(?:tốc độ )?([0-9]+(?:[.,][0-9]+)? kbit/s)',frag,re.I)
        if rate and scope and nk(rate[1]) in nk(scope) and 'rate_scope_confirmed' in cond:
            # Require exact rate token boundaries (500 vs 1500).
            if re.search(r'(?<!\w)'+re.escape(nk(rate[1]))+r'(?!\w)',nk(scope)):
                tags=(*tags,'rate_scope_confirmed','scope:'+rate[1])
        cable=re.fullmatch(r'(?:loại )?cáp (A|B|C|D)',frag,re.I)
        if cable:tags=(*tags,'scope:cable '+cable[1])
        hits.extend(c for c in cond if c in tags)
        scoped=bool(scope and (nk(scope)==nk(frag) or any(t.startswith('scope:') and re.search(r'(?<!\w)'+re.escape(nk(t[6:]))+r'(?!\w)',nk(scope)) for t in tags)))
        if not hits and not scoped:return None
        scope_matched|=scoped;matched.update(hits);used.append({'quote':frag,'conditions':sorted(set(hits)),'scope_match':scoped})
    if not scope_matched or matched!=cond:return None
    return {c:State.PASS for c in matched},used

def split_numeric(option):
    s=textclean(option)
    # Exact operator and full quantity parse downstream; no arbitrary code or clauses.
    ops=dict(REL);ops.update({'không vượt quá':'le','không thấp hơn':'ge','không quá':'le','không ít hơn':'ge','có giá trị bằng':'eq'})
    pattern=r'(.+?)\s+('+'|'.join(re.escape(x) for x in sorted(ops,key=len,reverse=True))+r')\s+(.+)'
    m=re.fullmatch(pattern,s,re.I)
    if m:return m[1],ops[m[2].casefold()],(m[3],),m[2]
    m=re.fullmatch(r'(.+?)\s+(?:nằm trong khoảng|từ)\s+(.+?)\s+(?:đến|tới)\s+(.+)',s,re.I)
    if m:return m[1],'range',(m[2],m[3]),'range'
    return None

@dataclass(frozen=True)
class Plan:
    q:NumericClaim
    conditions:tuple
    context:tuple
    property_quote:str
    relation_quote:str
    quantity_quotes:tuple
    exact:bool
    link:str='approximate'
    def public(self):
        return {'entity':self.q.entity,'attribute':self.q.attribute,'scope':self.q.scope,'operator':self.q.relation,
                'property_quote':self.property_quote,'relation_quote':self.relation_quote,'quantity_quotes':self.quantity_quotes,
                'condition_quotes':self.context,'exact_link':self.exact,'link_kind':self.link}
    def states(self):return dict(self.conditions)

def plans_for(engine,entity,option,frags):
    parsed=split_numeric(option)
    if not parsed:return []
    prop,op,vals,opquote=parsed
    if ambiguous_property(prop):return []
    exact=[];approx=[]
    for attr in engine.kb.attributes(entity):
        al=aliases(attr)
        link=link_kind(prop,al)
        isexact=link is not None
        # Only shortlist shared content words; model can reject. Never compare fact value.
        t=tokens(prop)
        if not isexact and re.search(r'\b(?:không|chưa|ngoại trừ|nếu|khi|trừ|hoặc|và|luôn|mọi|chỉ)\b',prop,re.I):continue
        if not isexact and not any(t & tokens(a) for a in al):continue
        for scope in engine.kb.scopes(entity,attr):
            rows=engine.kb.properties[(entity,attr,scope)]
            dims={r.quantity[0].semantic if r.relation=='range' else r.quantity.semantic for r in rows if r.quantity is not None}
            if len(dims)!=1:continue
            c=context_for(rows,scope,frags)
            if c is None:continue
            dim=next(iter(dims))
            try:
                values=tuple(Quantity.read(v,dim) for v in vals)
                q=NumericClaim(entity,attr,scope,op,values if op=='range' else values[0])
            except (ValueError,TypeError,ArithmeticError,KeyError):continue
            plan=Plan(q,tuple(sorted(c[0].items())),tuple(x['quote'] for x in c[1]),prop,opquote,vals,isexact,link or 'approximate')
            (exact if isexact else approx).append(plan)
    # If exact link exists, do not add unrelated approximate ones.
    unique=list(dict.fromkeys(exact or approx))
    # A bare shared parent term (e.g. an input/output property without direction)
    # provides no evidence to disambiguate; do not ask a model to invent context.
    if not exact and len({(p.q.attribute,p.q.scope) for p in unique})>1:
        t=tokens(prop)
        if t and all(any(t<=tokens(a) for a in aliases(p.q.attribute)) for p in unique):return []
    return unique if len(unique)<=3 else []

def select_plan(ai,prompt,labels):
    from .choice_funnel import ResidentScorer,Config
    scorer=ResidentScorer(ai,Config(min_mass=.05,max_calls=1,max_tokens=2048,budget_s=3.0),time.monotonic()+3.0)
    scores,mass=scorer(prompt,labels)
    return scores,mass,scorer.input_tokens

def safe_hint(h,bid,txt):
    if not isinstance(h,dict) or h.get('source')!=bid:return False
    a,b=h.get('start'),h.get('end');m=h.get('null_margin')
    if type(a)is not int or type(b)is not int or not 0<=a<b<=len(txt) or b-a>700 or txt[a:b]!=h.get('text'):return False
    if type(m) not in (int,float) or not math.isfinite(m) or m<=0:return False
    # Whole sentence boundaries. Never accept a number stripped of its qualifier.
    bounds={0,len(txt),*(x.end() for x in re.finditer(r'[.!?](?=\s|$)',txt))}
    return a in bounds and b in bounds

def ground(reader,stem,opts,binding,ctx,labels,deadline,checks=None,routes=None):
    """Reader strictly navigates graph-bound paragraphs; tables reported separately.
    Missing plan means no graph-bound passage: abstain, do not search unrelated chapters.
    """
    report={'calls':0,'hints':{},'latency_ms':0,'automatic_answer_allowed':False,'routing':'graph_bound_only','table_routes':{}}
    t=time.monotonic()
    try:
        for label in labels[:2]:
            if time.monotonic()>=deadline:break
            refs=(routes or {}).get(label,[])
            report['table_routes'][label]=[r for r in refs if r['kind']=='table']
            hits=[];seen=set()
            for ref in refs:
                bid=ref['source'];b=blocks().get(bid,{})
                if bid in seen or not ref['reader_eligible'] or bid not in binding.get('matched_blocks',()) or b.get('kind')!='paragraph' or b.get('blocked') or b.get('source_issue') or set(b.get('pdf_pages',[]))&issue_pages():continue
                txt=b.get('text','')
                if not 40<=len(txt)<=1500 or b.get('page_mapping_status') not in ('human_approved','ocr_page_corroborated','scan_page_confirmed'):continue
                hits.append((bid,txt));seen.add(bid)
            if not hits:continue
            hits=hits[:2];report['calls']+=1
            pred=reader.score(contextual_claim(stem,opts[label],'multi_answer'),[txt for _,txt in hits])
            if len(pred)!=len(hits):continue
            for (bid,txt),p in zip(hits,pred):
                if not p:continue
                a,b=p.get('start'),p.get('end')
                if type(a)is not int or type(b)is not int or not 0<=a<b<=len(txt) or txt[a:b]!=p.get('span'):continue
                bounds=sorted({0,len(txt),*(x.end() for x in re.finditer(r'[.!?](?=\s|$)',txt))})
                lo=max(i for i in bounds if i<=a);hi=min(i for i in bounds if i>=b)
                h={'source':bid,'start':lo,'end':hi,'text':txt[lo:hi],'null_margin':p.get('null_margin'),'pdf_pages':blocks()[bid]['pdf_pages'],'navigation_only':True}
                if safe_hint(h,bid,txt):report['hints'].setdefault(label,[]).append(h)
    except Exception as exc:report['reason']=type(exc).__name__+': '+str(exc)[:120]
    report['latency_ms']=round((time.monotonic()-t)*1000,3)
    return report

def run(raw,binding,*,engine=None,ai=None,select=None,reader=None,ctx=None,budget_s=4.5):
    from sample_parser import split_sample
    t=time.monotonic();deadline=t+budget_s
    out={'status':'abstain','candidate':None,'automatic_answer_allowed':False,'selection':'none','model_calls':0,'model_attempts':0,'reader_calls':0,'checks':{},'plans':{},'latency_ms':0}
    try:
        item=split_sample(raw)
        if not item:return out
        (_,kind),stem,opts=item
        if kind not in ('single_choice','multi_answer') or not 2<=len(opts)<=6 or len(stem)>700 or any(len(v)>250 for v in opts.values()) or len(set(map(nk,opts.values())))!=len(opts):return out
        if re.search(r'\b(?:hình|sơ đồ|đồ thị|ảnh)\b',stem,re.I):return out
        eng=engine or Engine();parsed=parse_intent(stem,eng.kb)
        if not parsed:return out
        entity,negative,frags=parsed;out['entity']=entity
        per={k:plans_for(eng,entity,v,frags) for k,v in opts.items()}
        out['plans']={k:[p.public() for p in ps] for k,ps in per.items()}
        routes=graph_route(eng,per,binding,deadline);out['evidence_routes']=routes
        # Only consistent attribute links for identical property surface across options.
        def consistent(combo):
            seen={}
            for p in combo:
                key=nk(p.property_quote);val=(p.q.attribute,p.q.scope)
                if key in seen and seen[key]!=val:return False
                seen[key]=val
            return True
        if all(per.values()):
            combos=[]
            for x in itertools.product(*per.values()):
                if time.monotonic()>=deadline:break
                if consistent(x):combos.append(x)
                if len(combos)>3:break
        else:combos=[]
        out['plan_count']=len(combos)
        if time.monotonic()>=deadline:out['reason']='budget';return out
        if not combos or len(combos)>3:
            out['reason']='unresolved or excessive interpretations'
            if reader is not None:
                out['reader']=ground(reader,stem,opts,binding,ctx,[k for k in opts if not per[k]] or list(opts),deadline,routes=routes);out['reader_calls']=out['reader']['calls']
            return out
        if len(combos)==1 and all(p.exact for p in combos[0]):
            chosen=combos[0];out['selection']='unique_cpu'
        else:
            if select is None and ai is None:out['reason']='neural selection unavailable';return out
            # Distinguish interpretation from answer selection; use same letter
            # format as the resident model's existing FINAL: scorer.
            prompt,labels=selection_prompt(entity,frags,combos);out['model_attempts']=1
            out['selection_labels']={k:i for i,k in enumerate(labels[:-1])};out['reject_label']=labels[-1]
            scores,mass,n=(select or (lambda p,l:select_plan(ai,p,l)))(prompt,labels)
            out.update(scores=scores,label_mass=mass,input_tokens=n,model_calls=1)
            if set(scores)!=set(labels) or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in scores.values()) or abs(sum(scores.values())-1)>1e-4 or type(mass) not in (int,float) or not math.isfinite(mass) or not .05<=mass<=1.0 or type(n)is not int or not 0<n<=2048:raise ValueError('invalid finite-choice scores')
            ranking=sorted(scores,key=scores.get,reverse=True);winner=ranking[0]
            if winner==labels[-1] or scores[winner]<.65 or scores[winner]-scores[ranking[1]]<.20:
                out['reason']='uncertain neural interpretation'
                if reader is not None:
                    out['reader']=ground(reader,stem,opts,binding,ctx,list(opts),deadline,routes=routes);out['reader_calls']=out['reader']['calls']
                return out
            chosen=combos[labels.index(winner)];out['selection']='neural_id';out['selected_plan']=winner
        if time.monotonic()>deadline:out['reason']='budget';return out
        out['selected_interpretation']={k:p.public() for k,p in zip(opts,chosen)}
        selected_routes=graph_route(eng,{k:[p] for k,p in zip(opts,chosen)},binding,deadline);out['selected_evidence_routes']=selected_routes
        for label,p in zip(opts,chosen):
            out['checks'][label]=eng.evaluate(p.q,binding,p.states(),min(deadline,time.monotonic()+.08))
        states={k:State(v['state']) for k,v in out['checks'].items()};states={k:negate(v) if negative else v for k,v in states.items()}
        cand=verify_options(states,kind)
        if cand is not None:
            out.update(status='candidate',candidate=cand)
            # Dynamic reader grounding on neural interpretations only. A span in
            # a proof's source block is corroborating navigation, not entailment.
            if reader is not None and out['selection']=='neural_id':
                out['reader']=ground(reader,stem,opts,binding,ctx,list(opts),deadline,out['checks'],routes=selected_routes);out['reader_calls']=out['reader']['calls']
                linked=[]
                for label,check in out['checks'].items():
                    source_ids={bid for proof in check.get('evidence',[]) for bid in proof.get('source',{}).get('block_ids',[])}
                    if any(h['source'] in source_ids for h in out['reader']['hints'].get(label,[])):linked.append(label)
                out['reader_linked_labels']=linked
                out['reader_source_linked_candidate']=cand if set(linked)==set(opts) else None
        else:
            out['reason']='incomplete symbolic proof'
            if reader is not None:
                out['reader']=ground(reader,stem,opts,binding,ctx,[k for k,v in states.items() if v==State.UNKNOWN] or list(opts),deadline,routes=selected_routes);out['reader_calls']=out['reader']['calls']
        if time.monotonic()>deadline:out.update(status='abstain',candidate=None,reason='budget')
    except Exception as exc:out.update(status='abstain',candidate=None,reason=type(exc).__name__+': '+str(exc)[:150])
    finally:
        out['latency_ms']=round((time.monotonic()-t)*1000,3)
        if time.monotonic()>deadline:out.update(status='abstain',candidate=None,reason='budget',reader_source_linked_candidate=None)
    return out
