"""Open-world inference over typed source records. Advisory only in DEV2.7.
No fuzzy matching, closed-world negation, implicit conditions or neural execution.
"""
import json,re,time
from fractions import Fraction as F
from dataclasses import asdict
from .universal_ir import Quantity,NumericClaim,EdgeClaim,TableClaim,Logic
from .universal_knowledge import knowledge,eligible
from .constraints import State,all_of,any_of,negate,compare,entail
from .matching import verify_options
from ..bridge import norm

# Language aliases of attributes, not protocol-specific facts or answer templates.
ALIASES={
 'bit rate':('tốc độ bit','tốc độ truyền bit'),
 'common mode voltage':('điện áp chế độ chung','điện áp đồng pha'),
 'termination resistance':('điện trở kết thúc','điện trở đầu cuối'),
 'data field length':('chiều dài trường dữ liệu','độ dài trường dữ liệu'),
 'identifier width':('độ dài định danh','độ rộng định danh','số bit định danh'),
 'crc width':('độ dài crc','số bit crc'),
 'lrc width':('độ dài lrc','số bit lrc'),
 'segment length':('chiều dài đoạn mạng','chiều dài đoạn'),
 'cable length':('chiều dài cáp','độ dài cáp'),
 'frame length':('độ dài khung','chiều dài khung'),
 'payload length':('chiều dài dữ liệu hữu ích','độ dài tải hữu ích'),
 'user data length':('chiều dài dữ liệu người dùng',),
 'base station current':('dòng điện cơ bản của trạm',),
 'minimum frame length':('độ dài khung tối thiểu',),
 'distance between devices':('khoảng cách giữa thiết bị',),
}
EDGE_ALIASES={"requires":("yêu cầu","đòi hỏi"),"supports":("hỗ trợ",),"contains":("chứa","bao gồm"),"excludes":("loại trừ",),"detects":("phát hiện",),"precedes":("đứng trước",),"encodes":("mã hóa",),"depends_on":("phụ thuộc vào",)}
REL={'là':'eq','bằng':'eq','không bằng':'ne','ít nhất':'ge','không nhỏ hơn':'ge','nhiều nhất':'le','không lớn hơn':'le','lớn hơn':'gt','nhỏ hơn':'lt','tối thiểu':'minimum','tối thiểu là':'minimum','tối đa':'maximum','tối đa là':'maximum'}
INTENT=re.compile(r'(?:theo giáo trình,? )?(?:những |các )?(?:nhận định|phát biểu|mệnh đề) nào (?:sau đây )?(đúng|sai|không đúng) về (.+?)\?',re.I)

def textclean(x):return re.sub(r'\s+',' ',x).strip().rstrip('.').strip()
def result(state=State.UNKNOWN,reason=None,proofs=()):return {'state':state.value,'reason':reason,'evidence':list(proofs),'automatic_answer_allowed':False}
def provenance(r):return {'id':r.id,'kind':r.kind,'source':r.source,'conditions':list(r.conditions),'exceptions':list(r.exceptions),'scope':r.scope,'relation':r.relation,'record_authorization':False}

def applicable(r,conditions):
    c=[conditions.get(x,State.UNKNOWN) for x in r.conditions]
    e=[conditions.get(x,State.UNKNOWN) for x in r.exceptions]
    if State.FAIL in c or State.PASS in e:return State.FAIL
    return State.PASS if all(v==State.PASS for v in c) and all(v==State.FAIL for v in e) else State.UNKNOWN

def limits(r):
    """Return exact lower/upper bound and inclusivity. An endpoint is not
    automatically an attainable value, except records explicitly marked extrema."""
    rel,v=r.relation,r.quantity
    if rel=='range':return (v[0].value,True,v[1].value,True)
    x=v.value
    if rel=='eq':return (x,True,x,True)
    if rel in ('minimum','ge'):return (x,True,None,False)
    if rel=='maximum':return (None,False,x,True)
    if rel=='lt':return (None,False,x,False)
    raise ValueError('unsupported fact operator')

def intersect(a,b):
    al,ai,ah,aj=a;bl,bi,bh,bj=b
    l,i=(bl,bi) if al is None or bl is not None and bl>al else (al,ai) if bl is None or al>bl else (al,ai and bi)
    h,j=(bh,bj) if ah is None or bh is not None and bh<ah else (ah,aj) if bh is None or ah<bh else (ah,aj and bj)
    return l,i,h,j

def empty(a):
    l,i,h,j=a;return l is not None and h is not None and (l>h or l==h and not(i and j))

def target_bounds(q):
    if q.relation=='range':return q.value[0].value,True,q.value[1].value,True
    x=q.value.value
    return {'eq':(x,True,x,True),'ge':(x,True,None,False),'gt':(x,False,None,False),'le':(None,False,x,True),'lt':(None,False,x,False)}.get(q.relation)

def numeric_eval(rows,q,deadline,with_z3=False):
    # Intersect only within identical explicit entity/attribute/scope/conditions.
    # Conditions with differing contexts may all be true, but do not silently join.
    if not rows:return State.UNKNOWN,'no bound source'
    if len({(tuple(r.conditions),tuple(r.exceptions)) for r in rows})!=1:return State.UNKNOWN,'different condition sets'
    dimension=q.value[0].semantic if q.relation=='range' else q.value.semantic
    if any(r.quantity is None or (r.quantity[0].semantic if r.relation=='range' else r.quantity.semantic)!=dimension for r in rows):return State.UNKNOWN,'untyped or incompatible record'
    a=(None,False,None,False)
    for r in rows:a=intersect(a,limits(r))
    if empty(a):return State.UNKNOWN,'inconsistent bounds'
    # Exact extrema have distinct meanings. Validate endpoint consistency.
    witnesses=[r.quantity.value for r in rows if r.relation in ('eq','minimum','maximum')]
    if any(empty(intersect(a,(w,True,w,True))) for w in witnesses):return State.UNKNOWN,'inconsistent endpoint'
    if q.relation in ('minimum','maximum'):
        exact={r.quantity.value for r in rows if r.relation==q.relation}
        if len(exact)>1:return State.UNKNOWN,'conflicting extremum'
        if exact:return compare(next(iter(exact)),'eq',q.value.value),None
        if any((w<q.value.value if q.relation=='minimum' else w>q.value.value) for w in witnesses):return State.FAIL,None
        # Merely bounding a quantity does not establish an exact extremum.
        return State.UNKNOWN,'no exact extremum'
    if q.relation=='witness':
        if q.value.value in witnesses:return State.PASS,None
        if empty(intersect(a,(q.value.value,True,q.value.value,True))):return State.FAIL,None
        return State.UNKNOWN,'feasible value not established'
    if q.relation=='ne':
        b=(q.value.value,True,q.value.value,True)
        state=State.PASS if empty(intersect(a,b)) else State.FAIL if a==b else State.UNKNOWN
    else:
        b=target_bounds(q)
        if b is None:return State.UNKNOWN,'unsupported relation'
        state=State.PASS if intersect(a,b)==a else State.FAIL if empty(intersect(a,b)) else State.UNKNOWN
        # A witnessed counterexample can refute a universal constraint even if bounds overlap.
        if state==State.UNKNOWN and q.relation in ('ge','gt','le','lt') and any(compare(w,q.relation,q.value.value)==State.FAIL for w in witnesses):state=State.FAIL
    # Optional SMT agreement only for interval entailment (not witness reasoning).
    if with_z3 and q.relation in ('eq','ne','ge','gt','le','lt'):
        facts=[];lo,li,hi,hj=a
        if lo is not None:facts.append(('x','ge' if li else 'gt',lo))
        if hi is not None:facts.append(('x','le' if hj else 'lt',hi))
        # A disjoint/singleton result must agree with the solver. Witness counterexamples
        # are already established directly and may not follow as universal negation.
        if facts and state!=State.UNKNOWN:
            import importlib.util
            if importlib.util.find_spec('z3') is not None:
                ms=int((deadline-time.monotonic())*1000)
                if ms<1:return State.UNKNOWN,'budget'
                check=entail(facts,('x',q.relation,q.value.value),ms)
                if check!=state:return State.UNKNOWN,'SMT disagreement or timeout'
    return state,None if state!=State.UNKNOWN else 'insufficient relation proof'

class Engine:
    def __init__(self,kb=None):self.kb=knowledge() if kb is None else kb
    def evaluate(self,q,binding,conditions=None,deadline=None,depth=0,with_z3=False):
        if deadline is None:deadline=time.monotonic()+.1
        if conditions is None:conditions={}
        if depth>4 or time.monotonic()>deadline:return result(reason='budget')
        if not isinstance(conditions,dict) or len(conditions)>128 or any(type(k)is not str or type(v)is not State for k,v in conditions.items()):return result(reason='invalid condition context')
        try:
            if type(q)is Logic:
                rr=[self.evaluate(x,binding,conditions,deadline,depth+1,with_z3) for x in q.args]
                ss=[State(x['state']) for x in rr];st=negate(ss[0]) if q.op=='not' else all_of(ss) if q.op=='and' else any_of(ss)
                return result(st,proofs=[p for x in rr for p in x['evidence']])
            if type(q)is NumericClaim:rr=self.kb.properties.get((q.entity,q.attribute,q.scope),[])
            elif type(q)is EdgeClaim:rr=self.kb.edges.get((q.entity,q.predicate,json.dumps(q.object,ensure_ascii=False,sort_keys=True),q.scope),[])
            elif type(q)is TableClaim:
                row=self.kb.rows.get(('table_cells',f'{q.table_id}:{q.row}:{q.column}'))
                if not row or row.raw.get('header')!=q.header or tuple(row.raw.get('row_context',[]))!=q.row_context:return result(reason='coordinate context mismatch')
                if not eligible(row,binding) or applicable(row,conditions)!=State.PASS:return result(reason='unbound or unverified cell')
                if type(row.raw.get('value'))is not str:return result(reason='non-text cell')
                return result(State.PASS if row.raw['value']==q.value else State.FAIL,proofs=[provenance(row)])
            else:return result(reason='unknown expression')
            accepted=[]
            for r in rr:
                if time.monotonic()>deadline:return result(reason='budget')
                a=applicable(r,conditions)
                if a==State.FAIL:continue
                if a==State.UNKNOWN:return result(reason='unresolved conditions')
                if not eligible(r,binding):return result(reason='unverified, conflicting or unbound record')
                accepted.append(r)
            if not accepted:return result(reason='no applicable source')
            if type(q)is EdgeClaim:
                # Stored relation (including 'excludes') is evaluated as written.
                # No complement, inverse, transitive closure or functional inference.
                if len({r.raw.get('polarity') for r in accepted})!=1:return result(reason='conflicting edge polarity')
                st,reason=State.PASS,None
            else:st,reason=numeric_eval(accepted,q,deadline,with_z3)
            if time.monotonic()>deadline:return result(reason='budget')
            return result(st,reason,[provenance(r) for r in accepted])
        except (ValueError,KeyError,TypeError,ArithmeticError):return result(reason='invalid source or expression')
    def compile_option(self,entity,option,scope=None):
        """Data-driven exact attribute linking. No guessed scope or conditions."""
        s=textclean(option);linked=[]
        for attr in self.kb.attributes(entity):
            aliases=(attr,*ALIASES.get(norm(attr),()))
            for alias in aliases:
                m=re.match(re.escape(alias)+r'\s+',s,re.I)
                if not m:continue
                rest=s[m.end():]
                if scope not in self.kb.scopes(entity,attr):continue
                rows=self.kb.properties[(entity,attr,scope)];dims={r.quantity[0].semantic if r.relation=='range' else r.quantity.semantic for r in rows if r.quantity is not None}
                if len(dims)!=1:continue
                dim=next(iter(dims));q=None
                try:
                    rng=re.fullmatch(r'(?:nằm trong khoảng|từ)\s+(.+?)\s+(?:đến|tới)\s+(.+)',rest,re.I)
                    if rng:q=NumericClaim(entity,attr,scope,'range',(Quantity.read(rng[1],dim),Quantity.read(rng[2],dim)))
                    else:
                        for op in sorted(REL,key=len,reverse=True):
                            z=re.fullmatch(re.escape(op)+r'\s+(.+)',rest,re.I)
                            if z:q=NumericClaim(entity,attr,scope,REL[op],Quantity.read(z[1],dim));break
                except (ValueError,KeyError,ArithmeticError):continue
                if q:linked.append(q)
        if scope is not None:
            for (e,pred,obj,sc),rows in self.kb.edges.items():
                if e!=entity or sc!=scope:continue
                value=json.loads(obj)
                if type(value)is not str:continue
                for alias in (pred,*EDGE_ALIASES.get(pred,())):
                    if norm(s)==norm(alias+' '+value):linked.append(EdgeClaim(entity,pred,value,scope))
                    if norm(s)==norm('không '+alias+' '+value):linked.append(Logic('not',(EdgeClaim(entity,pred,value,scope),)))
        unique=list(dict.fromkeys(linked))
        return unique[0] if len(unique)==1 else None
    def audit(self,raw,binding,scope=None,conditions=None,budget_ms=80):
        from sample_parser import split_sample
        t=time.monotonic();deadline=t+min(max(budget_ms,0),200)/1000
        out={'candidate':None,'checks':{},'compiled':{},'automatic_answer_allowed':False,'status':'abstain','scope':scope}
        try:
            item=split_sample(raw)
            if not item:return out
            (_,kind),stem,opts=item;m=INTENT.fullmatch(textclean(stem))
            if not m or kind not in ('single_choice','multi_answer') or len(set(map(norm,opts.values())))!=len(opts):return out
            entity=self.kb.entity(m[2]);out['entity']=entity
            if not entity:return out
            negative=m[1].casefold()!='đúng'
            for label,option in opts.items():
                if time.monotonic()>deadline:return out
                q=self.compile_option(entity,option,scope)
                if q is None:out['checks'][label]=result(reason='not uniquely compiled');continue
                out['compiled'][label]={'type':type(q).__name__,'expression':str(q)}
                out['checks'][label]=self.evaluate(q,binding,conditions,deadline)
            states={k:State(v['state']) for k,v in out['checks'].items()};states={k:negate(v) if negative else v for k,v in states.items()}
            if time.monotonic()<=deadline:
                out['candidate']=verify_options(states,kind);out['status']='candidate' if out['candidate'] is not None else 'abstain'
        except (ValueError,KeyError,TypeError,ArithmeticError):out['reason']='invalid input'
        finally:out['latency_ms']=round((time.monotonic()-t)*1000,3)
        return out
