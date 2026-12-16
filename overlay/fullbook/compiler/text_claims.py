"""DEV2.2–2.4 experiment: exact source-bound table claim compiler.
No model-supplied truth, no closed world, no arbitrary code execution.
Only explicit table references, complete row/column labels and exact scalar comparisons.
All other prose remains on the existing pipeline. Guard is opt-in for developer QA.
"""
import os,re,time,json,unicodedata
from fractions import Fraction
from functools import lru_cache
from . import text_reasoning as tr
from .constraints import State,all_of,any_of,negate,compare
from .matching import verify_options
from ..bridge import source_state
from canonical_v2253 import strip_metadata

NUM=re.compile(r'(?P<n>[+\-−]?\d{1,12}(?:[.,]\d{1,9})?)(?:\s*(?P<u>[A-Za-zµμΩ°%²³/]+))?')
PREFIX=re.compile(r'Theo bảng (\d+\.\d+)\s*[,;:]\s*(.+)',re.I)
LOOKUP=re.compile(r'(.+?) của (.+?) (?:là bao nhiêu|bằng bao nhiêu)\??',re.I)
SELECT=re.compile(r'(?:chọn (?:các )?(?:nhận định|phát biểu|phương án) (đúng|sai)|(?:nhận định|phát biểu|phương án) nào (?:sau đây )?(đúng|sai))\s*[?.]?',re.I)
ATOM=re.compile(r'(.+?) của (.+?) (không bằng|lớn hơn hoặc bằng|nhỏ hơn hoặc bằng|lớn hơn|nhỏ hơn|bằng|là) (.+)',re.I)
OPS={'là':'eq','bằng':'eq','không bằng':'ne','lớn hơn':'gt','nhỏ hơn':'lt','lớn hơn hoặc bằng':'ge','nhỏ hơn hoặc bằng':'le'}

def clean(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
def key(s):
    s=clean(s)
    return s[0].lower()+s[1:] if len(s)>3 and s[1].islower() else s

def scalar(s):
    if not isinstance(s,str):return None
    m=NUM.fullmatch(clean(s))
    if not m or re.fullmatch(r'[+\-−]?0\d+',m['n']):return None
    return Fraction(m['n'].replace('−','-').replace(',','.')), (m['u'] or '').replace('µ','μ')

@lru_cache(maxsize=1)
def index():
    tables,_,_=tr.navigation(); out={}; numbers={}
    for t in tables.values():
        n=t.get('number')
        if n:numbers.setdefault(n,[]).append(t['id'])
    for r in tr.records('table_cells').values():
        t=tables.get(r['table_id']);ctx=r.get('row_context');h=r.get('header')
        if not t or r['row']<=0 or r['column']<=0 or not isinstance(ctx,list) or not ctx or not isinstance(ctx[0],str) or not isinstance(h,str):continue
        # Include blocked cells in ambiguity detection, never choose another duplicate.
        if r['row']>=len(t['rows']) or r['column']>=len(t['rows'][r['row']]) or r['column']>=len(t['rows'][0]):continue
        if t['rows'][r['row']]!=ctx or t['rows'][0][r['column']]!=h:continue
        out.setdefault((r['table_id'],key(ctx[0]),key(h)),[]).append(r)
    return numbers,out

def lookup(number,row,header,binding):
    if not binding:return None
    nums,idx=index();ids=nums.get(number,[])
    if len(ids)!=1:return None
    hits=idx.get((ids[0],key(row),key(header)),[])
    if len(hits)!=1:return None
    r=hits[0];e=tr._compact('table_cells',r,binding,0)
    from .text_semantic import _eligible
    if not _eligible(e) or e['binding']!='runtime_block_match' or not e['source'].get('pdf_pages'):return None
    val=scalar(r['value'])
    if val is None:return None
    # Explicit table/row/header identifies the printed cell (not a general protocol claim).
    # A bare number can inherit only a literal unit printed in the row label.
    n,u=val
    if not u:
        m=re.search(r'\(([^()]+)\)\s*$',r['row_context'][0]);u=m[1] if m else ''
        u={'mét':'m'}.get(u,u).replace('µ','μ')
        if u and not re.fullmatch(r'[A-Za-zµμΩ°%²³/]+',u):return None
    if not u:return None  # Unitless codes/identifiers are not numerical quantities.
    return {'number':n,'unit':u,'record':r['id'],'source':e['source'],'conditions':r.get('conditions',[])}

def evaluate(expr,number,binding,depth=0):
    unknown={'state':State.UNKNOWN,'evidence':[]}
    if depth>3 or not isinstance(expr,dict):return unknown
    op=expr.get('op')
    if op in ('and','or') and set(expr)=={'op','args'} and isinstance(expr['args'],list) and 2<=len(expr['args'])<=4:
        children=[evaluate(a,number,binding,depth+1) for a in expr['args']]
        return {'state':(all_of if op=='and' else any_of)(c['state'] for c in children),'evidence':[e for c in children for e in c['evidence']]}
    if op=='not' and set(expr)=={'op','arg'}:
        r=evaluate(expr['arg'],number,binding,depth+1);return {**r,'state':negate(r['state'])}
    if op!='compare' or set(expr)!={'op','row','header','cmp','value'} or expr['cmp'] not in OPS.values() or not all(isinstance(expr[k],str) for k in ('row','header','value')):return unknown
    r=lookup(number,expr['row'],expr['header'],binding);v=scalar(expr['value'])
    if r is None or v is None or v[1]!=r['unit']:return unknown
    return {'state':compare(r['number'],expr['cmp'],v[0]),'evidence':[{**r,'number':str(r['number'])}]}

def compile_claim(s):
    s=clean(s).rstrip('.')
    # Explicit delimiter makes the conjunction unambiguous; no precedence guessing.
    parts=re.split(r';\s+và\s+',s,flags=re.I)
    if len(parts)>4:return None
    if 2<=len(parts)<=4:
        args=[compile_claim(p) for p in parts]
        return {'op':'and','args':args} if all(args) else None
    m=ATOM.fullmatch(s)
    if not m or not scalar(m[4]):return None
    return {'op':'compare','row':m[1],'header':m[2],'cmp':OPS[m[3].lower()],'value':m[4]}

def prove(q,binding,budget_ms=30):
    start=time.monotonic()
    if not isinstance(q,dict) or q.get('description') or not binding:return None
    kind=q.get('question_type');opts=q.get('options');raw=q.get('question')
    if kind not in ('single_choice','multi_answer') or not isinstance(raw,str) or len(raw)>600 or not isinstance(opts,dict) or not 2<=len(opts)<=6 or list(opts)!=list('ABCDEF'[:len(opts)]) or any(not isinstance(s,str) or len(s)>400 for s in opts.values()):return None
    m=PREFIX.fullmatch(clean(strip_metadata(raw,kind)))
    if not m:return None
    number,body=m.groups();lookup_match=LOOKUP.fullmatch(body);sel=SELECT.fullmatch(body);checks={};irs={}
    if lookup_match and kind=='single_choice':
        row,header=lookup_match.groups();irs={k:{'op':'compare','row':row,'header':header,'cmp':'eq','value':clean(v).rstrip('.')} for k,v in opts.items()}
    elif sel:
        irs={k:compile_claim(v) for k,v in opts.items()}
    else:return None
    # Every atom must be parsed and evaluated; even short-circuit logic cannot hide UNKNOWN.
    def complete(expr):
        if not expr:return False
        if expr['op'] in ('and','or'):return all(complete(x) for x in expr['args'])
        return evaluate(expr,number,binding)['state']!=State.UNKNOWN
    for k,ir in irs.items():
        if not complete(ir) or (time.monotonic()-start)*1000>budget_ms:return None
        r=evaluate(ir,number,binding);st=r['state'];st=negate(st) if sel and (sel[1] or sel[2]).lower()=='sai' else st
        checks[k]={'state':st.value,'ir':ir,'evidence':r['evidence']}
    ans=verify_options({k:State(v['state']) for k,v in checks.items()},kind)
    if ans is None or (time.monotonic()-start)*1000>budget_ms:return None
    return {'answer':','.join(ans) if isinstance(ans,list) else ans,'checks':checks,'table':number,'latency_ms':round((time.monotonic()-start)*1000,3)}

def native_candidate(q,binding):
    if os.getenv('AI4I_V226_CLAIM_MODE','off') not in ('shadow','guard'):return {'status':'unsupported'}
    from sample_parser import _scope
    item=_scope.get()
    # Exact standard-parser agreement; no uncertain parser, images or fixed-count commands.
    if item is None or item[0][1]!=q.get('question_type') or item[2]!=q.get('options') or clean(strip_metadata(q['question'],q['question_type'])).rstrip(' ?.')!=clean(item[1]).rstrip(' ?.'):return {'status':'unsupported'}
    r=prove(q,binding)
    if not r:return {'status':'unsupported'}
    mode=os.getenv('AI4I_V226_CLAIM_MODE');print('V226_CLAIM_'+mode.upper(),json.dumps(r,ensure_ascii=False),flush=True)
    if mode!='guard':return {'status':'unsupported'}
    return {'status':'solved','answer':r['answer'],'rule':'v226_claim_table','derivation':[r],'latency_ms':r['latency_ms']}
