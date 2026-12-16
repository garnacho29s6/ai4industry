"""Unified source-scoped advisory planner. No production hook or answer authorization.
Structured lookup is independent of retrieval ranks and of option values. Caller
binding remains mandatory. Neural adapters are navigation-only for unsupported
language; no model score, neighbour or metadata authorizes a proof.
"""
import copy,math,re,time
from collections import defaultdict
from fractions import Fraction
from .compiler298 import Compiler, norm, text, DEC, OP, ALIASES, SCOPES, context
from .verified297 import key,VerifiedKnowledge
from .verified299 import CompletedKnowledge,parse,SCALES,make_claim
from .language299p import TABLES,ATTR,SCOPED,EDGES
from .planner298 import Planner
from sample_parser import split_sample
from fullbook.compiler.constraints import State,negate,all_of,any_of
from fullbook.compiler.matching import verify_options
from .audit296 import digest
from .surface_metadata import surface
from .global296 import Index,fingerprint


def canon_context(c):
    if type(c)is dict:return key('_','_','_',c)[3]
    if type(c)is list:return tuple(c)
    raise ValueError('context shape')

def identity(entity,attribute,scope,conditions,mode,object_=None):
    return (entity,attribute,scope,canon_context(conditions),mode,object_)

def entry_key(e):
    return identity(e['entity'],e['attribute'],e['scope'],e.get('context',e.get('conditions')),e['mode'],e['value'] if e['mode']=='edge' else None)

class StructuredIndex:
    def __init__(self,p,v):
        self._entries={};self._legacy={};self._meta=defaultdict(set)
        for version,entries in [('297',p.compiler.v.entries),('299',v.entries)]:
            for e in entries:
                k=entry_key(e);rid=e['kind']+':'+e['id']
                if k in self._entries:raise ValueError('ambiguous exact key')
                self._entries[k]=(version,copy.deepcopy(e));self._meta[rid].add(' '.join([e['entity'],e['attribute'],e['scope'],e['mode']]))
                if version=='297' and e['mode']!='edge':
                    self._meta[rid].update(ALIASES.get(e['attribute'],'').split('|'))
                    self._meta[rid].update(surface(k,x) for k,x in e['context'].items())
                    self._meta[rid].update([e['scope'].replace('table ','Bảng '),*[s for s,k in SCOPES.items() if k==e['scope']]])
                if version=='299' and e['mode']!='edge':
                    self._meta[rid].update(ATTR[e['attribute']].split('|'))
                    self._meta[rid].update('Bảng '+k for k,(s,cond) in TABLES.items() if s==e['scope'] and cond==e['conditions'])
                    self._meta[rid].update(phrase for ent,phrase,s,cond,mode in SCOPED if (ent,s,cond,mode)==(e['entity'],e['scope'],e['conditions'],e['mode']))
                if e['mode']=='edge':
                    self._meta[rid].update(s[0] for s in EDGES if s[1:4]==(e['entity'],e['attribute'],e['scope']) and s[5]==e['value'])
        # Legacy numeric groups must still pass legacy request-time scope/binding gate.
        from fullbook.bridge import blocks
        from fullbook.compiler.adaptive_semantic import aliases
        inv=p.catalogue.inventory({'matched_blocks':frozenset(blocks()),'matched_assets':frozenset()})
        for g in inv['rows']:
            if not g['proof_group_ready']:continue
            k=(g['entity'],g['attribute'],g['scope']);self._legacy[k]=tuple('facts:'+i for i in g['record_ids'])
            for rid in self._legacy[k]:self._meta[rid].update([*k,*aliases(g['attribute'])])
        self.ids=frozenset(self._meta)
        assert len([r for r in self.ids if r.startswith('facts:')])==213 and len([r for r in self.ids if r.startswith('relationships:')])==19
    def lookup(self,k):
        if k not in self._entries:raise ValueError('no exact reviewed identity')
        return copy.deepcopy(self._entries[k])
    def old_claim(self,c):
        # Match all semantic fields already compiled by the older engine.
        version,e=self.lookup(identity(c['entity'],c['attribute'],c['scope'],c['context'],c['mode']))
        if version!='297' or c['dimension']!=e['dimension']:raise ValueError('old claim mismatch')
        return e['kind']+':'+e['id']
    def legacy_ids(self,report):
        ids=set()
        for p in report.get('selected_interpretation',{}).values():
            ids.update(self._legacy.get((p['entity'],p['attribute'],p['scope']),()))
        return sorted(ids)
    def metadata(self,cards):
        # Additive alternative navigation view. Original catalogue and vectors remain
        # untouched; E5 embeddings must be regenerated to use this changed text.
        if not self.ids<=set(c['id'] for c in cards):raise ValueError('metadata identity')
        return [dict(c,text=c['text']+' '+ ' '.join(sorted(x for x in self._meta[c['id']] if isinstance(x,str) and x)) if c['id'] in self.ids else c['text']) for c in cards]

NEW_TABLE=re.compile(r'Theo bảng (3\.2|4\.10|4\.11), với ([^,]+), (giá trị|nguyên văn) nào (đúng|sai) của (.+)\?',re.I)
NEW_SCOPE=re.compile(r'Theo giáo trình, xét (.+?) \(([^()]+)\), nhận định nào (đúng|sai) về (.+)\?',re.I)
NEW_LOGIC=re.compile(r'Theo giáo trình, xét mệnh đề: (.+)\?',re.I)
NEW_LOGIC_OPTIONS=re.compile(r'Theo giáo trình, nhận định nào (đúng|sai) về các quan hệ đã nêu\?',re.I)
OP299=OP|{'thuộc miền':'member','không thuộc miền':'not_member'}

def aliases_attr(s):
    found=[k for k,v in ATTR.items() if norm(s) in {norm(x) for x in v.split('|')}]
    return found

def quantity(s,dim,attribute):
    s=text(s)
    if dim=='literal':return s,None
    m=re.fullmatch(r'('+DEC+r')(?: (.+))?',s)
    if not m:raise ValueError('numeric syntax')
    value,unit=m.groups();unit=unit or ('count' if dim=='count' else None)
    if dim=='count':
        units={'Số trạm tối đa/đoạn':('trạm',),'stations per segment':('trạm',),'total stations':('trạm',),'repeaters':('bộ lặp',),'power source count':('nguồn','bộ nguồn'),'ASCII characters per byte':('ký tự','ký tự ASCII'),'backoff slots':('khe','khe chờ')}
        if unit in units.get(attribute,()):unit='count'
    if dim=='bit_time_ratio':unit={'chu kỳ bit':'bit_time','% chu kỳ bit':'percent_bit_time'}.get(unit,unit)
    parse(dim,value,unit);return value,unit

class Language:
    def __init__(self,index):
        self.index=index
        self.scopes={(norm(e),norm(p)):(e,s,c,m) for e,p,s,c,m in SCOPED}
        self.edges={}
        for phrase,e,a,s,c,obj in EDGES:
            # Older edge contexts are keyed as an explicit dict by VerifiedKnowledge.
            for ctx in (c,{f'condition:{i}':x for i,x in enumerate(c)}):
                try:version,entry=index.lookup(identity(e,a,s,ctx,'edge',obj))
                except ValueError:continue
                if norm(phrase) in self.edges:raise ValueError('duplicate edge surface')
                self.edges[norm(phrase)]=(version,entry)
        if len(self.edges)!=19:raise ValueError('missing edge language')
    def owned(self,stem):
        s=norm(stem)
        return bool(re.match(r'theo bảng (?:3\.2|4\.10|4\.11)\b',s) or s.startswith('theo giáo trình, xét ') or s.startswith('theo giáo trình, nhận định nào '))
    def compile_numeric(self,stem,opts):
        m=NEW_TABLE.fullmatch(stem)
        if m:
            table,entity,word,pol,attr=m.groups();scope,conditions=TABLES[table];mode='reported'
            # Entity is resolved only in the specified table, never from options.
            ens={k[0] for k in self.index._entries if k[2]==scope and norm(k[0])==norm(entity)}
            if len(ens)!=1:raise ValueError('unknown table row')
            entity=ens.pop()
        else:
            m=NEW_SCOPE.fullmatch(stem)
            if not m:raise ValueError('unsupported grammar')
            entity,phrase,pol,attr=m.groups();word=None
            try:entity,scope,conditions,mode=self.scopes[(norm(entity),norm(phrase))]
            except KeyError:raise ValueError('unsupported or incomplete scope')
        hits=[]
        for a in aliases_attr(attr):
            try:hits.append(self.index.lookup(identity(entity,a,scope,conditions,mode)))
            except ValueError:pass
        if len(hits)!=1 or hits[0][0]!='299':raise ValueError('unresolved or ambiguous property')
        e=hits[0][1];dim=e['dimension'];claims={};seen=set()
        if word is not None and (dim=='literal')!=(norm(word)=='nguyên văn'):raise ValueError('printed literal requires verbatim request')
        for label,s in opts.items():
            s=text(s)
            if word is not None or mode=='reported':op='eq';val=s
            elif mode=='literal':
                # Scoped byte-order enumeration; other strings are not inferred false.
                val={'byte thấp trước byte cao':'low_byte_first','byte cao trước byte thấp':'high_byte_first'}.get(norm(s));op='eq'
                if val is None:raise ValueError('unsupported byte order')
            else:
                dm=re.fullmatch(r'(.+?) (thuộc miền cho phép|không thuộc miền cho phép)',s,re.I)
                if dm:val=dm[1];op='member' if norm(dm[2])=='thuộc miền cho phép' else 'not_member'
                else:
                    mm=re.fullmatch(r'('+'|'.join(sorted(OP299,key=len,reverse=True))+r') (.+)',s,re.I)
                    if not mm:raise ValueError('operator required')
                    op=OP299[norm(mm[1])];val=mm[2]
            v,u=quantity(val,dim,e['attribute']);sig=(op,parse(dim,v,u))
            if sig in seen:raise ValueError('duplicate semantic option')
            seen.add(sig);claims[label]=make_claim(e,op=op,value=v,unit=u)
        return claims,norm(pol)=='sai',e['kind']+':'+e['id']
    def expression(self,s,depth=0):
        # Explicit parenthesized grouping, no implicit precedence, max depth/nodes
        # bounded in evaluation. "đồng thời" and "hoặc" must separate full atoms.
        s=text(s)
        if depth>4 or len(s)>1800:raise ValueError('logic budget')
        if s.startswith('Không đúng rằng (') and s.endswith(')'):
            return ('not',self.expression(s[len('Không đúng rằng ('):-1],depth+1))
        if s.startswith('(') and s.endswith(')'):
            inner=s[1:-1];nest=0;last=0;pieces=[];ops=[];i=0
            while i<len(inner):
                if inner[i]=='(':nest+=1
                elif inner[i]==')':nest-=1
                if nest<0:raise ValueError('logic parentheses')
                if nest==0:
                    sep=next((x for x in (' đồng thời ',' hoặc ') if inner.startswith(x,i)),None)
                    if sep:pieces.append(inner[last:i]);ops.append(sep);i+=len(sep);last=i;continue
                i+=1
            if nest or not ops or len(set(ops))!=1 or len(ops)>3:raise ValueError('explicit logic grouping required')
            pieces.append(inner[last:]);return ('and' if ops[0]==' đồng thời ' else 'or',tuple(self.expression(x,depth+1) for x in pieces))
        if norm(s) not in self.edges:raise ValueError('unreviewed proposition or scope')
        version,e=self.edges[norm(s)];return ('atom',version,e)
    def eval_expression(self,expr,binding,allowed,deadline,v297,v299,counter):
        counter[0]+=1
        if counter[0]>24 or time.monotonic()>=deadline:raise ValueError('logic budget')
        op=expr[0]
        if op=='atom':
            _,version,e=expr;rid=e['kind']+':'+e['id']
            if allowed is not None and rid not in allowed:raise ValueError('missing retrieved relation')
            remain=(deadline-time.monotonic())*1000
            if version=='297':
                c={k:copy.deepcopy(e[k]) for k in ('entity','attribute','scope','context','mode','dimension')}|{'op':'eq','value':e['value'],'unit':None}
                r=v297.evaluate(c,binding,remain)
            else:r=v299.evaluate(make_claim(e),binding,pool=allowed,budget_ms=remain)
            # Unknown or unbound atom cannot be hidden behind OR.
            if r['state']=='UNKNOWN':raise ValueError('unproved relation: '+str(r.get('reason')))
            return State(r['state']),r['evidence'],{rid}
        if op=='not':
            st,p,ids=self.eval_expression(expr[1],binding,allowed,deadline,v297,v299,counter);return negate(st),p,ids
        children=[self.eval_expression(x,binding,allowed,deadline,v297,v299,counter) for x in expr[1]]
        return (all_of if op=='and' else any_of)([x[0] for x in children]),[y for x in children for y in x[1]],set().union(*(x[2] for x in children))
    def signature(self,expr):
        op=expr[0]
        if op=='atom':return (op,expr[1],expr[2]['kind'],expr[2]['id'])
        if op=='not':
            if expr[1][0]=='not':return self.signature(expr[1][1])
            return (op,self.signature(expr[1]))
        return (op,tuple(sorted((self.signature(x) for x in expr[1]),key=repr)))
    def atom_ids(self,expr):
        if expr[0]=='atom':return {expr[2]['kind']+':'+expr[2]['id']}
        if expr[0]=='not':return self.atom_ids(expr[1])
        return set().union(*(self.atom_ids(x) for x in expr[1]))

class UnifiedPlanner:
    def __init__(self,cards):
        self.p=Planner(cards);self.v=CompletedKnowledge();self.index=StructuredIndex(self.p,self.v);self.language=Language(self.index);self.metadata_cards=self.index.metadata(cards);self.metadata_index=Index(self.metadata_cards)
    def navigation(self,query,dense_fn=None,bge_fn=None):
        # Preserve the original candidate pool and add metadata lexical ranks.
        # The E5 vector space and BGE inputs still refer to the original cards.
        nav=self.p.hybrid.retrieve(query,dense_fn,bge_fn)
        meta=self.metadata_index.lexical(query,k=24)
        union=list(dict.fromkeys(nav['pool']+[rid for rid,_ in meta]))
        if len(union)>106:raise ValueError('metadata navigation cap')
        return dict(nav,original_pool=nav['pool'],metadata_rank24=meta,pool=union,metadata_navigation_only=True)
    def evaluate(self,raw,binding,*,retrieval=False,pool=None,dense_fn=None,bge_fn=None,budget_ms=200):
        t=time.monotonic();out={'candidate':None,'checks':{},'reason':None,'automatic_answer_allowed':False,'model_calls':0,'route':'abstain'}
        def remain():return (deadline-time.monotonic())*1000
        try:
            if type(budget_ms) not in (int,float) or not math.isfinite(budget_ms) or budget_ms<=0:raise ValueError('budget')
            deadline=t+min(budget_ms,200)/1000
            if type(raw)is not str or len(raw)>3000:raise ValueError('input')
            if type(binding)is not dict or any(type(binding.get(k,())) not in (list,tuple,set,frozenset) for k in ('matched_blocks','mismatched_blocks','matched_assets','mismatched_assets')):raise ValueError('binding')
            binding=dict(binding)
            for k in ('matched_blocks','mismatched_blocks','matched_assets','mismatched_assets'):binding[k]=frozenset(binding.get(k,()))
            if any(type(x)is not str for k in ('matched_blocks','mismatched_blocks','matched_assets','mismatched_assets') for x in binding[k]):raise ValueError('binding IDs')
            if pool is not None and (type(pool) not in (list,tuple,set,frozenset) or len(pool)>128 or len(set(pool))!=len(pool) or not set(pool)<=set(self.p.hybrid.index.by)):raise ValueError('external pool')
            external=set(pool) if pool is not None else None
            item=split_sample(raw)
            if not item:raise ValueError('unsupported layout')
            (_,kind),stem,opts=item;stem=text(stem)
            if len(opts)>4:raise ValueError('option count')
            def verified_pool(ids):
                if not ids or not ids<=self.index.ids:raise ValueError('missing structured identity')
                if external is not None and not ids<=external:raise ValueError('external pool lacks exact record')
                return ids
            tf=NEW_LOGIC.fullmatch(stem);logical=NEW_LOGIC_OPTIONS.fullmatch(stem)
            if tf or logical:
                if tf:
                    if kind!='true_false' or {k:norm(v) for k,v in opts.items()}!={'A':'đúng','B':'sai'}:raise ValueError('TF shape')
                    expr=self.language.expression(tf[1]);exprs={'A':expr,'B':('not',expr)};negative=False
                else:
                    if kind not in ('single_choice','multi_answer'):raise ValueError('logic option kind')
                    exprs={k:self.language.expression(v) for k,v in opts.items()};negative=norm(logical[1])=='sai'
                # Duplicate expression, including case/spacing variants, is invalid.
                if len({digest(self.language.signature(x)) for x in exprs.values()})!=len(exprs):raise ValueError('duplicate proposition')
                ids=verified_pool(set().union(*(self.language.atom_ids(x) for x in exprs.values())))
                for k,x in exprs.items():
                    st,proof,_=self.language.eval_expression(x,binding,ids,deadline,self.p.compiler.v,self.v,[0]);out['checks'][k]={'state':st.value,'evidence':proof}
                states={k:State(v['state']) for k,v in out['checks'].items()};states={k:negate(v) for k,v in states.items()} if negative else states
                out.update(candidate=verify_options(states,kind),route='structured_logic',structured_ids=sorted(ids))
            elif self.language.owned(stem):
                if kind not in ('single_choice','multi_answer'):raise ValueError('numeric type')
                c,negative,rid=self.language.compile_numeric(stem,opts);ids=verified_pool({rid})
                r=self.v.options(c,binding,pool=ids,negative=negative,kind=kind,budget_ms=remain())
                out.update(checks=r['checks'],candidate=r['candidate'],route='structured_299',structured_ids=sorted(ids),compiled_claims=c)
                if kind=='multi_answer' and isinstance(out['candidate'],str):
                    labels=out['candidate'].split(',');out['candidate']=labels if len(labels)>=2 else None
            else:
                try:claims,k,negative,q=self.p.compiler.compile(raw)
                except (ValueError,TypeError,KeyError,AttributeError):
                    # Do not reinterpret a rejected known table/bound grammar as another grammar.
                    if re.match(r'theo bảng \d\.\d',norm(stem)) or norm(stem).startswith('theo giáo trình, với '):raise ValueError('rejected reviewed grammar')
                    r=self.p.evaluate(raw,binding,budget_ms=remain());out.update(r);out['model_calls']=0
                    if out.get('candidate') is not None:
                        ids=verified_pool(set(self.index.legacy_ids(r)));out.update(structured_ids=sorted(ids),route='structured_legacy')
                    elif retrieval and r.get('reason') in ('unsupported intent','unrecognized typed attribute','unsupported numeric claim','invalid or ambiguous property') and remain()>0:
                        # Advisory navigation ONLY. No claim is generated from ranking.
                        # Keep the exact stem, no option values or expected labels.
                        calls={'dense':0,'bge':0}
                        def dense(s):
                            if remain()<=0:raise ValueError('budget')
                            calls['dense']+=1;return dense_fn(s)
                        def bge(s,cards):
                            if remain()<=0:raise ValueError('budget')
                            calls['bge']+=1;return bge_fn(s,cards)
                        try:out['navigation']=self.navigation(stem,dense if dense_fn else None,bge if bge_fn else None)
                        finally:out['model_calls']=sum(calls.values());out['navigation_calls']=calls
                        out['route']='unresolved_navigation'
                else:
                    ids=verified_pool({self.index.old_claim(c) for c in claims.values()});r=self.p.compiler.bridge.plan(claims,binding,ids,k,negative,remain())
                    out.update(r,structured_ids=sorted(ids),compiled_claims=claims,route='structured_297')
                    if k=='multi_answer' and out['candidate'] is not None and len(out['candidate'])<2:out['candidate']=None
            if out.get('candidate') is None and not out.get('reason'):out['reason']='incomplete or nonunique proof'
            if remain()<=0:raise ValueError('budget')
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,RuntimeError) as e:out.update(candidate=None,reason=str(e)[:180])
        out['automatic_answer_allowed']=False;out['latency_ms']=(time.monotonic()-t)*1000
        return out
