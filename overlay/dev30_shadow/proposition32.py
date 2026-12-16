"""DEV3.2: bounded compositional, source-bound proposition compiler.
All leaves are explicit reviewed semantic surfaces. Retrieval constrains proof
availability only, never chooses truth. No implicit subjects, inverse edges,
transitive closure, fuzzy matches, or automatic-answer permission.
"""
import json,math,re,time
from pathlib import Path
from collections import defaultdict
from .compiler298 import norm
from .audit296 import digest
from .retrieval31 import TF, one, POLICY
from fullbook.bridge import blocks,verify_bank
from fullbook.compiler.contract import records
from fullbook.compiler.text_reasoning import issue_pages
from fullbook.compiler.constraints import State,all_of,any_of,negate
from fullbook.compiler.matching import verify_options
from sample_parser import split_sample

def clean(s):return norm(s).rstrip(' .?')
# Explicit separators only. Internal natural-language 'và' and 'hoặc' within
# a source atom are not operators. Mixed top-level AND/OR requires grouping.
SEPS={' đồng thời ':'and','; đồng thời ':'and','; và ':'and',', còn ':'and','; còn ':'and','; hoặc ':'or',' hoặc ':'or'}
STEM=re.compile(r'(?:các |những )?(?:nhận định|mệnh đề) (?:nào|sau đây nào|nào sau đây) (?:là )?(đúng|sai)')
# A stem explicitly licenses one subject for elliptical answer options. No
# default context and no transfer of an option's qualifiers to other options.
PARITY_STEM=re.compile(r'(?:với|trong|theo) (?:phương pháp )?(?:bit chẵn lẻ|parity) một chiều,? (?:các |những )?nhận định nào (?:là )?(đúng|sai) khi xét (?:các )?bit bị đảo')
def parity_clause(s):
    s=clean(s)
    m=re.fullmatch(r'(một|hai|ba|1|2|3) bit (?:lỗi|bị đảo) (chắc chắn được phát hiện|không được phát hiện|không chắc chắn được phát hiện)',s)
    if m:
        n={'1':'một','2':'hai','3':'ba'}.get(m[1],m[1]);pred=m[2]
        # 'not guaranteed' is weaker than 'not detected'; accept only where
        # the exact 1/2/3-bit model establishes the complement.
        return f'bit chẵn lẻ một chiều '+('' if pred=='chắc chắn được phát hiện' else 'không ')+f'phát hiện chắc chắn {n} bit bị đảo' if n!='hai' else ('bit chẵn lẻ một chiều phát hiện chắc chắn hai bit bị đảo' if pred=='chắc chắn được phát hiện' else 'bit chẵn lẻ một chiều không phát hiện được hai bit bị đảo')
    if s in ('có thể có lỗi số bit chẵn không bị phát hiện','có thể bỏ sót lỗi số bit chẵn'):return 'bit chẵn lẻ một chiều có thể bỏ sót lỗi số bit chẵn'
    if s in ('không thể có lỗi số bit chẵn không bị phát hiện','không thể bỏ sót lỗi số bit chẵn'):return 'bit chẵn lẻ một chiều không thể bỏ sót lỗi số bit chẵn'
    raise ValueError('unparsed parity claim')
class PropositionPlanner:
    def __init__(self,planner,r2p):
        verify_bank();self.p=planner;self.r2p=r2p;self.rows={};self.surfaces={};self.byblock=defaultdict(set)
        for e in json.loads(Path(__file__).with_name('propositions32.json').read_text()):
            rid=e['record'];r=records('relationships')[rid];b=e['block'];src=blocks()[b]
            if r['source']['block_ids']!=[b] or r.get('asset_id') or r.get('contradiction') or r['verification_status']!='reviewed_against_KB_transcription' or set(r['source']['pdf_pages'])&issue_pages():raise ValueError('ineligible relation '+rid)
            if digest(r)!=e['record_sha'] or digest(src)!=e['block_sha'] or e['witness'] not in src['text']:raise ValueError('source pin '+rid)
            if e['atom'] in self.rows:raise ValueError('duplicate atom')
            self.rows[e['atom']]=e;self.byblock[b].add('relationships:'+rid)
            for pol,k in [(True,'positive'),(False,'negative')]:
                for s in e[k]:
                    s=clean(s)
                    if s in self.surfaces:raise ValueError('duplicate surface')
                    self.surfaces[s]=('leaf',e['atom'],pol)
        self.allowed_ids=r2p.allowed_ids|{'relationships:'+e['record'] for e in self.rows.values()}
        self.catalogue_ids=set(planner.metadata_index.by)
    def parse(self,s,depth=0,counter=None):
        if counter is None:counter=[0]
        counter[0]+=1;s=clean(s)
        if depth>4 or counter[0]>24 or not s or len(s)>1800:raise ValueError('expression budget')
        # Complete atom before considering separators: e.g. CAN frame types.
        if s in self.surfaces:return self.surfaces[s]
        if s in self.p.language.edges:return ('existing',s)
        v=one(TF,s)
        if v is not None:return ('legacy',*v)
        for prefix in ('không đúng rằng ','không phải rằng '):
            if s.startswith(prefix):
                rest=s[len(prefix):]
                # Require parentheses on compound negation to avoid scope drift.
                child=self.parse(rest,depth+1,counter)
                if child[0] in ('and','or') and not (rest.startswith('(') and rest.endswith(')')):raise ValueError('ambiguous negation')
                return ('not',child)
        # Strip parentheses only if they surround the entire expression.
        nest=0;outer=s.startswith('(') and s.endswith(')');parts=[];ops=[];last=0;i=0
        while i<len(s):
            ch=s[i]
            if ch=='(':nest+=1
            elif ch==')':nest-=1
            if nest<0:raise ValueError('parentheses')
            if nest==0:
                if i<len(s)-1:outer=False
                sep=next((x for x in sorted(SEPS,key=len,reverse=True) if s.startswith(x,i)),None)
                if sep:
                    parts.append(s[last:i]);ops.append(SEPS[sep]);i+=len(sep);last=i;continue
            i+=1
        if nest:raise ValueError('parentheses')
        if outer:return self.parse(s[1:-1],depth+1,counter)
        if not ops or len(ops)>3 or len(set(ops))!=1:raise ValueError('unsupported proposition or ambiguous grouping')
        parts.append(s[last:]);return (ops[0],tuple(self.parse(x,depth+1,counter) for x in parts))
    def signature(self,e):
        op=e[0]
        if op=='not':
            c=e[1]
            if c[0]=='not':return self.signature(c[1])
            if c[0] in ('leaf','legacy'):return (c[0],c[1],not c[2])
            return ('not',self.signature(c))
        if op in ('and','or'):
            sig=tuple(sorted((self.signature(c) for c in e[1]),key=repr))
            if len(set(sig))!=len(sig):raise ValueError('duplicate subclaim')
            return (op,sig)
        return e
    def prove(self,e,binding,available,deadline,counter):
        counter[0]+=1
        if counter[0]>48 or time.monotonic()>=deadline:raise ValueError('proof budget')
        op=e[0]
        if op=='existing':
            expr=self.p.language.expression(e[1]);st,proof,ids=self.p.language.eval_expression(expr,binding,available,deadline,self.p.p.compiler.v,self.p.v,[0]);return st,proof,ids
        if op in ('leaf','legacy'):
            if op=='leaf':
                row=self.rows[e[1]];rid=row['record'];b=row['block'];h=row['record_sha'];bh=row['block_sha'];w=row['witness'];r=records('relationships')[rid]
            else:rid,r,h,b,bh,w=self.r2p.rows[e[1]]
            k='relationships:'+rid
            if k not in available or b not in binding.get('matched_blocks',()) or b in binding.get('mismatched_blocks',()):raise ValueError('missing retrieved or bound evidence')
            if digest(records('relationships')[rid])!=h or digest(blocks()[b])!=bh or w not in blocks()[b]['text']:raise ValueError('source integrity')
            if op=='legacy' and e[1]=='crc_low':
                from .verified299 import make_claim
                if self.p.v.evaluate(make_claim(self.r2p.crc),binding,pool={k},budget_ms=(deadline-time.monotonic())*1000)['state']!='PASS':raise ValueError('CRC review unavailable')
            elif set(r['source']['pdf_pages'])&issue_pages():raise ValueError('quarantine')
            return State.PASS if e[2] else State.FAIL,[{'record':k,'block':b,'pdf_pages':r['source']['pdf_pages'],'witness':w,'assertion':e[2]}],{k}
        if op=='not':
            st,p,ids=self.prove(e[1],binding,available,deadline,counter);return negate(st),p,ids
        # Strict proof policy: evaluate every child, even when truth is already
        # decided. Missing evidence cannot be concealed by OR/AND short circuit.
        children=[self.prove(c,binding,available,deadline,counter) for c in e[1]]
        return (all_of if op=='and' else any_of)([c[0] for c in children]),[p for c in children for p in c[1]],set().union(*(c[2] for c in children))
    def evaluate(self,raw,binding,pool=None,budget_ms=100):
        t=time.monotonic();o={'candidate':None,'checks':{},'proof_ids':[],'route':'proposition32','automatic_answer_allowed':False,'model_calls':0,'reason':None}
        try:
            if type(budget_ms) not in (float,int) or not math.isfinite(budget_ms) or budget_ms<=0:raise ValueError('budget')
            deadline=t+min(budget_ms,200)/1000
            if type(raw) is not str or len(raw)>3000:raise ValueError('input')
            if type(binding) is not dict or any(type(binding.get(k,())) not in (list,tuple,set,frozenset) for k in ('matched_blocks','mismatched_blocks')):raise ValueError('binding')
            item=split_sample(raw)
            if not item:raise ValueError('layout')
            (_,kind),stem,opts=item
            if not 2<=len(opts)<=4 or len(set(clean(v) for v in opts.values()))!=len(opts):raise ValueError('option shape')
            if kind=='true_false':
                if {k:clean(v) for k,v in opts.items()}!={'A':'đúng','B':'sai'}:raise ValueError('TF shape')
                e=self.parse(stem);plans={'A':e,'B':('not',e)};negative=False
            elif kind in ('single_choice','multi_answer'):
                m=STEM.fullmatch(clean(stem));parity=PARITY_STEM.fullmatch(clean(stem))
                if not m and not parity:raise ValueError('unsupported stem scope')
                plans={k:self.parse(parity_clause(v) if parity else v) for k,v in opts.items()};negative=(m or parity)[1]=='sai'
            else:raise ValueError('kind')
            sig=[self.signature(e) for e in plans.values()]
            if len(set(sig))!=len(sig):raise ValueError('duplicate semantic option')
            # An exact structured parse gives the key; optional external pool can
            # only remove candidates. Source-block expansion is exact provenance.
            if pool is None:available=self.allowed_ids;mode='structured'
            else:
                if type(pool) not in (list,tuple,set,frozenset) or len(pool)>256 or len(set(pool))!=len(pool) or not set(pool)<=self.catalogue_ids:raise ValueError('pool')
                available=set(pool);mode='retrieval_constrained'
                for i in pool:
                    c=self.p.metadata_index.cards[self.p.metadata_index.by[i]]
                    if c['source_mapping_valid']:
                        for b in c['block_ids']:
                            available.update(self.byblock.get(b,()));available.update(self.r2p.byblock.get(b,()))
            o['plans']=plans;o['lookup_mode']=mode;ids=set();counter=[0]
            for k,e in plans.items():
                st,proof,used=self.prove(e,binding,available,deadline,counter);ids.update(used)
                o['checks'][k]={'state':(negate(st) if negative else st).value,'evidence':proof}
            o['proof_ids']=sorted(ids);o['candidate']=verify_options({k:State(v['state']) for k,v in o['checks'].items()},kind)
            if time.monotonic()>=deadline:raise ValueError('budget')
            if o['candidate'] is None:o['reason']='nonunique or incomplete selection'
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,RuntimeError) as e:o.update(candidate=None,reason=str(e)[:180])
        o['latency_ms']=(time.monotonic()-t)*1000;return o
