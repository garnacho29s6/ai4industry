"""DEV2.1.3: bounded source-bound parity invariant, not a general TEXT compiler.
No benchmark IDs, option labels or expected answers are embedded in this rule.
Only exact-count inversion questions with fully parsed propositions are supported.
"""
import os,re,time,json,hashlib
from ..bridge import norm,blocks,source_state
from .constraints import State
from .matching import verify_options
from .contract import records
from canonical_v2253 import strip_metadata

ENTITY=r'(?:phương pháp )?(?:kiểm tra bằng )?(?:bit chẵn lẻ một chiều|parity một chiều|parity bit một chiều|parity đơn|single parity|one-dimensional parity)'
STEM=re.compile(r'(?:với|trong|xét) '+ENTITY+r'\s*[,;]\s*(?:(?:nhận định|phát biểu|phương án) nào (?:sau đây )?(?P<pol>đúng|sai) khi xét (?:các|số) bit bị đảo|(?:xét )?(?:chính xác )?số bit bị đảo\s*[,;:]\s*(?:nhận định|phát biểu|phương án) nào (?:sau đây )?(?P<pol2>đúng|sai))\s*\??')
VN={'một':1,'hai':2,'ba':3,'bốn':4,'năm':5,'sáu':6,'bảy':7,'tám':8,'chín':9,'mười':10}
COUNT=r'(?:[1-9][0-9]{0,5}|'+ '|'.join(VN)+r')'
EXACT=re.compile(r'(?:(?:đúng|chính xác) )?(?P<n>'+COUNT+r') bit (?:lỗi|bị đảo) (?P<neg>không )?(?:chắc chắn )?(?P<neg2>không )?(?:được phát hiện|bị phát hiện)')
CLASS=re.compile(r'(?:số bit (?:lỗi|bị đảo) (?P<p>chẵn|lẻ)|số (?P<p2>chẵn|lẻ) bit (?:lỗi|bị đảo)) (?P<neg>không )?(?:chắc chắn )?(?P<neg2>không )?(?:được phát hiện|bị phát hiện)')
EXISTS=re.compile(r'có thể có lỗi số bit (?P<p>chẵn|lẻ) không bị phát hiện')
# SHA of the exact reviewed paragraph. Prevent silent reinterpretation if source changes.
SOURCE_SHA='019eef7288078f05c0be8d232c0b742efab044179930a158a5dd375a388cd957'

def source_ok(binding):
    from .text_reasoning import issue_pages
    r=records('relationships').get('edge_rule_009',{})
    b=blocks().get('b00441',{})
    return bool(binding and r.get('subject')=='Parity một chiều' and r.get('predicate')=='detects' and r.get('object')=='số bit lỗi lẻ' and r.get('scope')=='đảo bit, parity đơn' and r.get('conditions')==['Không phát hiện số bit lỗi chẵn; HD=2.'] and r.get('exceptions')==[] and r.get('contradiction') is False and r.get('asset_id') is None and r.get('verification_status')=='reviewed_against_KB_transcription' and r.get('source')=={'block_ids':['b00441'],'pdf_pages':[85]} and 85 not in issue_pages() and source_state(r['source'],binding)=='runtime_block_match' and b.get('pdf_pages')==[85] and hashlib.sha256(b.get('text','').encode()).hexdigest()==SOURCE_SHA)

def proposition(s):
    s=norm(s).rstrip('.')
    m=EXACT.fullmatch(s)
    if m:
        if m['neg'] and m['neg2']:return None
        # "không chắc chắn" is modal, not the same as definitely undetected.
        if 'không chắc chắn' in s:return None
        n=VN[m['n']] if m['n'] in VN else int(m['n'])
        odd=bool(n%2);neg=bool(m['neg'] or m['neg2'])
        return {'type':'exact_count','n':n,'syndrome':n%2,'truth':odd!=neg}
    m=CLASS.fullmatch(s)
    if m:
        if (m['neg'] and m['neg2']) or 'không chắc chắn' in s:return None
        p=m['p'] or m['p2'];neg=bool(m['neg'] or m['neg2'])
        return {'type':'parity_class','class':p,'syndrome':int(p=='lẻ'),'truth':(p=='lẻ')!=neg}
    m=EXISTS.fullmatch(s)
    if m:return {'type':'exists_undetected','class':m['p'],'truth':m['p']=='chẵn'}
    return None

def prove(q,binding,budget_ms=20):
    start=time.monotonic()
    def expired():return (time.monotonic()-start)*1000>budget_ms
    if not isinstance(q,dict) or q.get('description') or q.get('question_type') not in ('single_choice','multi_answer'):return None
    raw=q.get('question');opts=q.get('options');kind=q['question_type']
    if not isinstance(raw,str) or len(raw)>500 or not isinstance(opts,dict) or not 2<=len(opts)<=6 or list(opts)!=list('ABCDEF'[:len(opts)]):return None
    # Preserve exact scope; no fuzzy matching, no partial stem consumption.
    m=STEM.fullmatch(norm(strip_metadata(raw,kind)))
    if not m:return None
    if not source_ok(binding):return None
    select_false=(m['pol'] or m['pol2'])=='sai';checks={}
    for k,s in opts.items():
        if not isinstance(s,str) or len(s)>240:return None
        p=proposition(s)
        if p is None or expired():return None
        checks[k]={**p,'selected':p['truth']!=select_false}
    states={k:State.PASS if p['selected'] else State.FAIL for k,p in checks.items()}
    ans=verify_options(states,kind)
    if ans is None or expired():return None
    return {'answer':','.join(ans) if isinstance(ans,list) else ans,'checks':checks,'source_block':'b00441','record':'edge_rule_009','pdf_page':85,'select_false':select_false,'rule':'parity_exact_inversion','latency_ms':round((time.monotonic()-start)*1000,3)}

def advisory(q,binding):
    r=prove(q,binding)
    if not r:return '',None
    entries=[]
    for k,p in r['checks'].items():
        if p['type']=='exact_count':detail=f"{p['n']} mod 2 = {p['syndrome']}"
        elif p['type']=='parity_class':detail=f"số {p['class']}, syndrome={p['syndrome']}"
        else:detail=f"tồn tại lỗi không phát hiện với số {p['class']}"
        entries.append(f"{k}: {detail}; mệnh đề {'ĐÚNG' if p['truth'] else 'SAI'}")
    packet='\n\nKiểm chứng parity đơn (PDF tr.85, b00441): XOR đổi khi số bit đảo lẻ, không đổi khi chẵn. HD=2 chỉ bảo đảm phát hiện mọi lỗi tối đa 1 bit, không giới hạn lỗi đúng 3 bit.\n'+'\n'.join(entries)+'\nXét '+('mệnh đề sai' if r['select_false'] else 'mệnh đề đúng')+'; kiểm tra đủ từng phương án, không bỏ sót.\n'
    return packet,r

def native_candidate(q,binding):
    # Only use exact standard-header questions, so ma2/ma3 cardinality or
    # uncertain TII/legacy parses cannot accidentally activate the guard.
    if os.getenv('AI4I_V226_TEXT_PROOF','off')!='guard':return {'status':'unsupported'}
    from sample_parser import _scope
    item=_scope.get()
    if item is None or item[0][1]!=q.get('question_type') or item[2]!=q.get('options') or norm(strip_metadata(q['question'],q['question_type'])).rstrip(' ?.')!=norm(item[1]).rstrip(' ?.'):return {'status':'unsupported'}
    r=prove(q,binding)
    if not r:return {'status':'unsupported'}
    print('V226_TEXT_PROOF_GUARD',json.dumps(r,ensure_ascii=False),flush=True)
    return {'status':'solved','answer':r['answer'],'rule':'v226_text_proof_parity','derivation':[{'source_block':r['source_block'],'record':r['record'],'checks':r['checks']}],'latency_ms':r['latency_ms']}
