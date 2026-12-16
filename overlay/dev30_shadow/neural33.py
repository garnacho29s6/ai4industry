"""DEV3.3: finite neural hypotheses, independently checked by bounded equivalence.
No neural score can establish truth or equivalence. No automatic answer authority.
Only explicit, complete proposition clauses; exact legacy proofs retain precedence.
"""
import hashlib,json,math,re,time
from collections import defaultdict
from .proposition32 import clean,SEPS,STEM,PARITY_STEM,parity_clause
from fullbook.compiler.constraints import State,negate
from fullbook.compiler.matching import verify_options
from sample_parser import split_sample

# Conservative phrase-level rewrites, not an NLI model. Never delete negation,
# modal qualifiers, numbers, entity names or context. Order is preserved.
# Only applied to complete propositions which match a reviewed surface after rewrite.
EQUIVALENCES=(
 ('dùng để','được sử dụng để'),('dùng để','được dùng để'),
 ('dùng để','sử dụng để'),('có khả năng','có thể'),
 ('một bit bị lật','một bit bị đảo'),('hai bit bị lật','hai bit bị đảo'),('ba bit bị lật','ba bit bị đảo'),
 ('lỗi nhất thời','lỗi tạm thời'),('lỗi kéo dài','lỗi lâu dài'),
 ('nhiễu nhất thời','nhiễu tạm thời'),
 ('không bắt buộc tham gia','không nhất thiết phải tham gia'),('không bắt buộc tham gia','không nhất thiết tham gia'),
 ('tốc độ truyền','tốc độ truyền dẫn'),('được đánh dấu bằng','được đánh dấu bởi'),
 ('có quyền nhận token','được quyền nhận token'),
 ('hỏi tuần tự','thăm dò tuần tự'),('đọc biến','đọc giá trị biến'),
 ('chứa các nhóm opc group','chứa opc group'),('chứa các opc item','chứa opc item'),
 ('bức điện','điện tín'),('trở đầu cuối','điện trở đầu cuối'),
 ('toàn hệ thống truyền thông ngừng làm việc','toàn hệ thống truyền thông ngừng hoạt động'),
 ('triệt tiêu dòng một chiều','loại bỏ thành phần dòng một chiều'),
 ('dựa trên com thuần túy','dựa vào com thuần túy'),('dựa trên ole-automation','dựa vào ole-automation'),
 ('phải được bổ sung vào','phải được thêm vào'),
 ('không quy định','không đặc tả'),('quy định giao thức lớp ứng dụng','đặc tả giao thức lớp ứng dụng'),
)
# Use canonical left hand side. Longest phrase first, single substitution pass;
# no approximate token distance or bag-of-words equivalence.
MAP={b:a for a,b in EQUIVALENCES if a!=b}
PAT=re.compile(r'(?<![\w-])(?:'+'|'.join(re.escape(x) for x in sorted(MAP,key=len,reverse=True))+r')(?![\w-])')
def equivalent_form(s):
    s=clean(s)
    # Canonicalize both directions where left side is also a right side.
    # No recursive replacement, punctuation stays significant.
    return PAT.sub(lambda m:MAP[m[0]],s)
def qid(s):return hashlib.sha256(s.encode()).hexdigest()

def split_expr(s):
    depth=0;outer=s.startswith('(') and s.endswith(')');parts=[];ops=[];start=0;i=0
    while i<len(s):
        if s[i]=='(':depth+=1
        elif s[i]==')':depth-=1
        if depth<0:raise ValueError('parentheses')
        if depth==0:
            if i<len(s)-1:outer=False
            sep=next((x for x in sorted(SEPS,key=len,reverse=True) if s.startswith(x,i)),None)
            if sep:
                parts.append(s[start:i]);ops.append(SEPS[sep]);i+=len(sep);start=i;continue
        i+=1
    if depth:raise ValueError('parentheses')
    if outer:return 'group',[s[1:-1]]
    if not ops:return None,None
    if len(ops)>3 or len(set(ops))!=1:raise ValueError('ambiguous grouping')
    return ops[0],parts+[s[start:]]

class NeuralPlanner:
    def __init__(self,prop):
        self.prop=prop;self.cards={};self.index=defaultdict(set)
        for surface,expr in sorted(prop.surfaces.items()):
            ident=qid(surface);self.cards[ident]={'id':ident,'text':surface};self.index[equivalent_form(surface)].add((ident,expr))
        self.cards=dict(sorted(self.cards.items()));self.fingerprint=qid(json.dumps(list(self.cards.values()),sort_keys=True,ensure_ascii=False))
    def tree(self,s,queries,depth=0,count=None):
        if count is None:count=[0]
        count[0]+=1;s=clean(s)
        if depth>4 or count[0]>24 or not s or len(s)>1200:raise ValueError('expression budget')
        # Existing grammar remains authoritative; no rewriting of accepted plans.
        try:return self.prop.parse(s)
        except ValueError:pass
        for prefix in ('không đúng rằng ','không phải rằng '):
            if s.startswith(prefix):
                child=s[len(prefix):];e=self.tree(child,queries,depth+1,count)
                if e[0] in ('and','or') and not (child.startswith('(') and child.endswith(')')):raise ValueError('ambiguous negation')
                return ('not',e)
        op,parts=split_expr(s)
        if op=='group':return self.tree(parts[0],queries,depth+1,count)
        if op:return (op,tuple(self.tree(x,queries,depth+1,count) for x in parts))
        ident=qid(s);queries[ident]=s;return ('hypothesis',ident)
    def prepare(self,raw):
        if type(raw) is not str or len(raw)>3000:raise ValueError('input')
        item=split_sample(raw)
        if not item:raise ValueError('layout')
        (_,kind),stem,opts=item;queries={}
        if not 2<=len(opts)<=4 or len(set(clean(v) for v in opts.values()))!=len(opts):raise ValueError('option shape')
        if kind=='true_false':
            if {k:clean(v) for k,v in opts.items()}!={'A':'đúng','B':'sai'}:raise ValueError('TF shape')
            e=self.tree(stem,queries);plans={'A':e,'B':('not',e)};negative=False
        elif kind in ('single_choice','multi_answer'):
            m=STEM.fullmatch(clean(stem));parity=PARITY_STEM.fullmatch(clean(stem))
            if not m and not parity:raise ValueError('unsupported stem scope')
            plans={k:self.tree(parity_clause(v) if parity else v,queries) for k,v in opts.items()};negative=(m or parity)[1]=='sai'
        else:raise ValueError('kind')
        if not queries:raise ValueError('no neural hypothesis required')
        if len(queries)>16:raise ValueError('query budget')
        return kind,plans,negative,queries
    def lexical(self,query,k=8):
        # Baseline only, not verification: word and character trigram overlap.
        def features(s):
            s=clean(s);return set(s.split())|{'#'+s[i:i+3] for i in range(len(s)-2)}
        a=features(query);rank=[]
        for i,c in self.cards.items():
            b=features(c['text']);rank.append((i,len(a&b)/max(1,len(a|b))))
        return [i for i,_ in sorted(rank,key=lambda x:(-x[1],x[0]))[:k]]
    def exact_pool(self,q):
        # Deterministic comparator, not a neural result. Exposes whether neural is
        # actually needed within this equivalence class.
        return sorted(i for i,_ in self.index.get(equivalent_form(q),()))
    def link(self,q,ids):
        if type(ids) not in (list,tuple) or len(ids)>24 or any(type(i) is not str for i in ids) or len(set(ids))!=len(ids) or not set(ids)<=self.cards.keys():raise ValueError('invalid hypothesis pool')
        matches=self.index.get(equivalent_form(q),set())
        # Global ambiguity check is independent of ranking and pool membership.
        meanings={e for _,e in matches}
        if len(meanings)!=1:raise ValueError('unknown or ambiguous equivalence')
        valid=sorted(i for i,e in matches if i in ids)
        if not valid:raise ValueError('verified hypothesis missing from pool')
        return next(iter(meanings)),valid
    def evaluate(self,raw,binding,proposals,budget_ms=200,evidence_pool=None):
        t=time.monotonic();o={'candidate':None,'route':'neural33_shadow','automatic_answer_allowed':False,'model_calls':0,'proof_ids':[],'checks':{},'links':{},'reason':None}
        try:
            if type(budget_ms) not in (int,float) or not math.isfinite(budget_ms) or budget_ms<=0:raise ValueError('budget')
            deadline=t+min(budget_ms,200)/1000
            kind,plans,negative,queries=self.prepare(raw)
            if type(proposals) is not dict or set(proposals)!=set(queries):raise ValueError('proposal query identity')
            links={}
            for i,q in queries.items():
                expr,ids=self.link(q,proposals[i]);links[i]=expr;o['links'][i]={'surface':q,'matched_ids':ids,'ir':expr}
            def resolve(e):
                if e[0]=='hypothesis':return links[e[1]]
                if e[0]=='not':return ('not',resolve(e[1]))
                if e[0] in ('and','or'):return (e[0],tuple(resolve(c) for c in e[1]))
                return e
            plans={k:resolve(e) for k,e in plans.items()};sig=[self.prop.signature(e) for e in plans.values()]
            if len(set(sig))!=len(sig):raise ValueError('duplicate semantic options')
            available=self.prop.allowed_ids
            if evidence_pool is not None:
                if type(evidence_pool) not in (list,tuple,set,frozenset) or len(evidence_pool)>256 or not set(evidence_pool)<=self.prop.catalogue_ids:raise ValueError('invalid evidence pool')
                available=available & set(evidence_pool)
            if type(binding) is not dict or any(type(binding.get(k,())) not in (list,tuple,set,frozenset) for k in ('matched_blocks','mismatched_blocks')):raise ValueError('binding')
            used=set();counter=[0]
            for k,e in plans.items():
                st,proof,ids=self.prop.prove(e,binding,available,deadline,counter);used.update(ids);o['checks'][k]={'state':(negate(st) if negative else st).value,'evidence':proof}
            if time.monotonic()>=deadline:raise ValueError('budget')
            o['proof_ids']=sorted(used);o['candidate']=verify_options({k:State(v['state']) for k,v in o['checks'].items()},kind);o['plans']=plans
            if o['candidate'] is None:o['reason']='nonunique or incomplete selection'
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,RuntimeError) as e:o.update(candidate=None,reason=str(e)[:180])
        o['latency_ms']=(time.monotonic()-t)*1000
        return o

class NeuralShadow:
    """Internal second-stage replay interface. No HTTP/client proposal endpoint.
    Inference provider lives outside the proof engine; baseline is never mutated.
    """
    def __init__(self,shadow):
        if shadow.prop is None:raise ValueError('DEV3.2 required')
        self.shadow=shadow;self.planner=NeuralPlanner(shadow.prop)
    def inspect(self,raw,proposals,baseline=None,existing=None):
        # Only use an existing shadow result supplied by trusted internal caller.
        old=self.shadow.inspect(raw,baseline) if existing is None else existing
        if old.get('raw_sha256')!=qid(raw):raise ValueError('shadow result identity')
        if old.get('candidate') is not None:return dict(old,neural33_status='existing proof retained')
        if 'visual' in str(old.get('reason','')).lower() or (baseline and (baseline.get('visual_tokens') or baseline.get('image_assets') or str(baseline.get('route','')).lower() in ('vision','multimodal','image'))):return dict(old,neural33_status='visual route excluded')
        item=split_sample(raw)
        if item is None:return dict(old,neural33_status='layout excluded')
        if re.search(r'(?i)\b(?:hình|ảnh|sơ đồ)\s*(?:\d|minh họa|bên dưới|sau|trên)',item[1]):return dict(old,neural33_status='visual reference excluded')
        result=self.planner.evaluate(raw,self.shadow.binding,proposals)
        if result['candidate'] is None:return dict(old,neural33_status='abstain',neural33=result)
        if not set(result['proof_ids'])<=self.shadow.prop.allowed_ids or not result['proof_ids']:raise ValueError('proof identity')
        from .integration import canonical
        (_,kind),_,opts=item;v=canonical(result['candidate'],kind,opts)
        if v is None:return dict(old,neural33_status='invalid candidate')
        return dict(old,candidate=v,route='neural33_shadow',proof_ids=result['proof_ids'],checks=result['checks'],reason=None,agreement=(v==old['baseline_prediction']) if old.get('baseline_prediction') is not None else None,neural33_status='verified hypothesis',neural33=result,latency_ms=old['latency_ms']+result['latency_ms'])
