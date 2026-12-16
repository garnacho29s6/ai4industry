"""DEV3.1 bounded source-led retrieval-to-plan. Read-only, no model authority.
Full-consumption grammar maps natural propositions to a finite semantic IR;
retrieved IDs only constrain evidence availability, never choose truth or scope.
Unsupported clauses, ambiguity, missing evidence => UNKNOWN for entire question.
"""
import re,time,math,hashlib,json
from collections import defaultdict
from .compiler298 import norm,text
from .audit296 import digest
from fullbook.bridge import blocks,verify_bank
from fullbook.compiler.contract import records
from fullbook.compiler.text_reasoning import issue_pages
from fullbook.compiler.constraints import State,negate
from fullbook.compiler.matching import verify_options
from sample_parser import split_sample

# Semantic atoms with fixed meaning; aliases concern language only. Each atom
# has a source-reviewed proof policy below; negative forms are explicit complements.
# The grammar is bounded and intentionally not a general Vietnamese NLI system.
TF=[
 (r'(?:trong|với) (?:cơ chế|phương pháp) chủ/tớ,? (?:một )?trạm tớ (?:được phép |có thể )?(?:tự phát tín hiệu lên bus|tự gửi tín hiệu|truy nhập bus) (?:mà )?(?:không có|không cần) yêu cầu (?:của |từ )?trạm chủ',('slave_request',False)),
 (r'(?:trong|với) (?:cơ chế|phương pháp) chủ/tớ,? (?:một )?trạm tớ chỉ (?:được phép |có thể )?(?:phát tín hiệu|gửi tín hiệu|truy nhập bus) khi (?:có|nhận) yêu cầu (?:của |từ )?trạm chủ',('slave_request',True)),
 (r'(?:trong |với )?mã manchester,? (?:thông tin bit|giá trị bit|bit) (?:được thể hiện qua|được biểu diễn bằng|được mã hóa bằng) (?:sự )?(?:chuyển mức|sườn xung) ở giữa chu kỳ bit',('manchester_mid',True)),
 (r'(?:trong |với )?mã manchester,? (?:thông tin bit|giá trị bit|bit) không (?:được thể hiện qua|được biểu diễn bằng|được mã hóa bằng) (?:sự )?(?:chuyển mức|sườn xung) ở giữa chu kỳ bit',('manchester_mid',False)),
 (r'trong can(?: cổ điển)?,? (?:mã căn cước identifier|identifier|mã định danh) của (?:thông báo|bản tin) (?:biểu thị|chỉ ra|biểu diễn) địa chỉ đích(?: cố định)? của (?:thông báo|bản tin)',('can_destination',False)),
 (r'trong can(?: cổ điển)?,? (?:mã căn cước identifier|identifier|mã định danh) của (?:thông báo|bản tin) không (?:biểu thị|chỉ ra|biểu diễn) địa chỉ đích(?: cố định)? của (?:thông báo|bản tin)',('can_destination',True)),
 (r'trong foundation fieldbus(?: theo giáo trình)?,? mỗi thiết bị (?:có|chỉ có) một khối tài nguyên duy nhất và khối này không liên kết với các khối khác',('ff_resource',True)),
 (r'trong foundation fieldbus(?: theo giáo trình)?,? mỗi thiết bị (?:có|chỉ có) một khối tài nguyên duy nhất và khối này (?:có liên kết|liên kết) với các khối khác',('ff_resource',False)),
]
# An intent consists of a full stem grammar and a closed vocabulary of semantic
# alternatives. A pattern is not a gold answer; every choice is evaluated independently.
INTENTS=[
 ('rs485_mode',r'(?:trong|với) cấu hình rs-485 (?:dùng|sử dụng) hai dây (?:dẫn )?tín hiệu(?: như giáo trình mô tả| theo giáo trình)?,? chế độ truyền(?: thông)? nào (?:được sử dụng|được phép)',[
  (r'half-duplex|hai chiều gián đoạn|bán song công',('rs485_half',True)),(r'full-duplex|hai chiều toàn phần|song công toàn phần',('rs485_half',False)),(r'chỉ truyền một chiều(?: cố định)?|simplex|đơn công',('rs485_half',False)),(r'không có truyền hai chiều',('rs485_half',False))]),
 ('modbus_modes',r'(?:trong|với) mạng modbus chuẩn,? (?:các |những )?nhận định nào về hai chế độ truyền ascii và rtu là (?:đúng|sai)',[
  (r'ascii (?:biểu diễn|mã hóa) một byte(?: thông báo| dữ liệu)? thành hai ký tự (?:ascii )?hex',('ascii_two',True)),
  (r'rtu (?:biểu diễn|mã hóa) một byte bằng một ký tự 8 bit dữ liệu',('rtu_one',True)),
  (r'các thiết bị trong cùng mạng (?:bắt buộc |phải )?(?:xen kẽ|trộn) ascii và rtu',('modbus_uniform',False)),
  (r'các thiết bị trong cùng mạng phải (?:dùng|sử dụng) chế độ truyền thống nhất',('modbus_uniform',True)),
  (r'ascii (?:biểu diễn|mã hóa) một byte(?: thông báo| dữ liệu)? thành một ký tự (?:ascii )?hex',('ascii_two',False)),
  (r'rtu (?:biểu diễn|mã hóa) một byte bằng hai ký tự 8 bit dữ liệu',('rtu_one',False))]),
 ('tdma',r'(?:theo mô tả|trong|với) (?:phương pháp|cơ chế) tdma,? (?:các |những )?nhận định nào (?:đúng|sai)',[
  (r'mỗi trạm được phân (?:một )?khe thời gian truy nhập nhất định',('tdma_slot',True)),
  (r'các trạm có thể trao đổi thông tin trực tiếp trong khe được phép',('tdma_direct',True)),
  (r'mọi trạm phải đợi va chạm rồi mới phát',('tdma_slot',False)),
  (r'bắt buộc mọi thông báo đều được truyền qua một master',('tdma_direct',False)),
  (r'mỗi trạm không được phân khe thời gian truy nhập nhất định',('tdma_slot',False)),
  (r'các trạm không thể trao đổi thông tin trực tiếp trong khe được phép',('tdma_direct',False))]),
 ('crc_order',r'(?:khi đưa|khi truyền) mã crc(?:16| 16 bit) của modbus rtu (?:vào khung truyền|vào khung thông báo|trên dây),? thứ tự hai byte(?: theo giáo trình)? là gì',[
  (r'byte thấp trước byte cao|byte thấp đi trước byte cao',('crc_low',True)),
  (r'byte cao trước byte thấp|byte cao đi trước byte thấp',('crc_low',False)),
  (r'hai byte phát đồng thời|hai byte được truyền đồng thời',('crc_low',False)),
  (r'thứ tự thay đổi theo giá trị crc',('crc_low',False))]),
]
# Existing relation IDs and checked semantic witnesses. The witness is an exact
# substring of the reviewed transcription, not a fuzzy similarity claim.
# A separate previously reviewed manifest is used for CRC on a quarantined page.
POLICY={
 'slave_request':(1,'chỉ có quyền truy nhập bus và gửi tín hiệu đi khi có yêu cầu'),
 'manchester_mid':(13,'Bit 1 được mã hóa bằng sườn lên, bit 0 bằng sườn xuống của xung ở giữa chu kỳ bit'),
 'can_destination':(25,'Mã căn cước không nói lên địa chỉ đích của thông báo'),
 'ff_resource':(44,'Trong mỗi thiết bị chỉ có một khối tài nguyên duy nhất. Một khối tài nguyên chỉ đứng một mình, không bao giờ có liên kết với các khối khác.'),
 'rs485_half':(15,'hệ thống chỉ có thể làm việc với chế độ hai chiều gián đoạn'),
 'ascii_two':(33,'mỗi byte trong thông báo được gửi thành hai ký tự ASCII 7 bit'),
 'rtu_one':(34,'mỗi byte trong thông báo được gửi thành một ký tự 8 bit'),
 'modbus_uniform':(32,'Chế độ truyền cũng như các tham số phải giống nhau đối với tất cả các thành viên của một mạng Modbus'),
 'tdma_slot':(4,'mỗi trạm được phân một thời gian truy nhập bus nhất định'),
 'tdma_direct':(5,'Mỗi trạm đều có khả năng đảm nhiệm vai trò chủ động trong giao tiếp trực tiếp với các trạm khác'),
 'crc_low':(37,'byte thấp của mã CRC được gửi đi trước, tiếp sau là byte cao'),
}

def clean(x):return norm(x).rstrip(' .?')
def one(patterns,s):
    matches=[v for pat,v in patterns if re.fullmatch(pat,s)]
    return matches[0] if len(matches)==1 else None

def compile_question(raw):
    item=split_sample(raw)
    if not item:raise ValueError('layout')
    (_,kind),stem,opts=item;s=clean(stem)
    if len(opts)>6 or len({clean(v) for v in opts.values()})!=len(opts):raise ValueError('duplicate/options')
    if kind=='true_false':
        if {k:clean(v) for k,v in opts.items()}!={'A':'đúng','B':'sai'}:raise ValueError('TF shape')
        hit=one(TF,s)
        if hit is None:raise ValueError('unsupported proposition')
        a,p=hit;return kind,stem,{'A':(a,p),'B':(a,not p)},False,'proposition'
    hits=[(name,options) for name,pat,options in INTENTS if re.fullmatch(pat,s)]
    if len(hits)!=1:raise ValueError('unsupported or ambiguous intent')
    name,patterns=hits[0]
    if name in ('rs485_mode','crc_order') and kind!='single_choice':raise ValueError('exclusive intent requires single choice')
    if kind not in ('single_choice','multi_answer'):raise ValueError('option kind')
    categories=[tuple(i for i,(pat,_) in enumerate(patterns) if re.fullmatch(pat,clean(v))) for v in opts.values()]
    if any(len(c)!=1 for c in categories) or len(set(categories))!=len(categories):raise ValueError('unknown or duplicate semantic alternative')
    plans={k:one(patterns,clean(v)) for k,v in opts.items()}
    if any(v is None for v in plans.values()):raise ValueError('unparsed option')
    # Mutually equivalent true alternatives or duplicate proposition polarity cannot
    # be silently accepted. False alternatives of an exclusive enum are distinct.
    if name in ('modbus_modes','tdma') and len(set(plans.values()))!=len(plans):raise ValueError('duplicate proposition')
    return kind,stem,plans,s.endswith('sai'),name

# Explicit source and row context required; no conditions filled from retrieved values.
TABLE_QUESTION=re.compile(r'(?:Trong|Theo) bảng (\d+\.\d+)(?: của giáo trình)?, đối với ([^,()]+?)(?: \(([^()]+)\))?, (.+?) được ghi là bao nhiêu\?',re.I)
TABLE_LITERAL=re.compile(r'(?:Trong|Theo) bảng (\d+\.\d+)(?: của giáo trình)?, đối với ([^,()]+?)(?: \(([^()]+)\))?, nội dung nguyên văn của (.+?) là gì\?',re.I)
TABLE_REVERSED=re.compile(r'(?:Trong|Theo) bảng (\d+\.\d+)(?: của giáo trình)?, (.+?) ghi cho ([^,()]+?)(?: \(([^()]+)\))? là bao nhiêu\?',re.I)

def rewrite_table(raw):
    item=split_sample(raw)
    if not item:return None
    (_,kind),stem,opts=item
    if kind!='single_choice':return None
    s=text(stem);hit=TABLE_QUESTION.fullmatch(s);word='giá trị'
    if hit:table,entity,ctx,attr=hit.groups()
    else:
        hit=TABLE_LITERAL.fullmatch(s)
        if hit:table,entity,ctx,attr=hit.groups();word='nguyên văn'
        else:
            hit=TABLE_REVERSED.fullmatch(s)
            if not hit:return None
            table,attr,entity,ctx=hit.groups()
    # No free-form expansion: full source grammar validates all these fields.
    target=f'Theo bảng {table}, với {entity}'+(f' ({ctx})' if ctx else '')+f', {word} nào đúng của {attr}?'
    return 'Câu 1. (Chọn 1 đáp án)\n'+target+'\n'+'\n'.join(f'{k}. {v}' for k,v in opts.items()),stem,opts

class RetrievalToPlan:
    def __init__(self,planner):
        verify_bank();self.planner=planner;self.cards=planner.metadata_index;self.rows={};self.byblock=defaultdict(set)
        for atom,(n,w) in POLICY.items():
            rid=f'edge_rule_{n:03}';r=records('relationships')[rid];bs=r['source']['block_ids']
            if len(bs)!=1 or w not in blocks()[bs[0]]['text'] or r.get('contradiction') or r.get('asset_id') or r['verification_status']!='reviewed_against_KB_transcription':raise ValueError('witness '+rid)
            self.rows[atom]=(rid,r,digest(r),bs[0],digest(blocks()[bs[0]]),w)
            self.byblock[bs[0]].add('relationships:'+rid)
        self.allowed_ids=planner.index.ids|{'relationships:'+v[0] for v in self.rows.values()}
        for rid in planner.index.ids:
            card=self.cards.cards[self.cards.by[rid]]
            if card['source_mapping_valid']:
                for b in card['block_ids']:self.byblock[b].add(rid)
        self.crc=next(e for e in planner.v.entries if e['id']=='edge_rule_037' and e['mode']=='edge')
    def retrieve(self,stem,opts=None):
        # Separate option-conditioned lexical pools preserve diverse evidence.
        # No labels, gold, answer scores or proof IDs are injected into retrieval.
        queries=[stem]+[stem+' '+v for v in sorted(set(opts or []))]
        return list(dict.fromkeys(i for q in queries for i,_ in self.cards.lexical(q,k=16)))
    def evaluate(self,raw,binding,pool=None,budget_ms=100):
        t=time.monotonic();o={'candidate':None,'checks':{},'proof_ids':[],'automatic_answer_allowed':False,'route':'retrieval_to_plan','model_calls':0,'reason':None}
        try:
            if type(budget_ms) not in (int,float) or not math.isfinite(budget_ms) or budget_ms<=0:raise ValueError('budget')
            deadline=t+min(budget_ms,200)/1000
            if type(raw)is not str or len(raw)>3000:raise ValueError('input')
            table=rewrite_table(raw)
            if table:
                rewritten,stem,opts=table;kind='single_choice'
                _,target,_=split_sample(rewritten)
                if self.planner.language.owned(target):
                    claims,negative,rid=self.planner.language.compile_numeric(target,opts);required={rid}
                else:
                    claims,_,negative,_=self.planner.p.compiler.compile(rewritten);required={self.planner.index.old_claim(c) for c in claims.values()}
            else:kind,stem,plans,negative,intent=compile_question(raw)
            if not isinstance(binding,dict):raise ValueError('binding')
            if pool is None:
                _,_,opts=split_sample(raw);pool=self.retrieve(stem,[] if kind=='true_false' else opts.values())
            if type(pool) not in (list,tuple,set,frozenset) or len(pool)>256 or len(set(pool))!=len(pool) or not set(pool)<=set(self.cards.by):raise ValueError('retrieval pool')
            found=set(pool);available=set(found)
            # Only exact shared provenance of a retrieved card; no fuzzy graph edges.
            for i in found:
                card=self.cards.cards[self.cards.by[i]]
                if card['source_mapping_valid']:
                    for b in card['block_ids']:available.update(self.byblock.get(b,()))
            if table:
                if not required or not required<=available:raise ValueError('missing retrieved table identity')
                r=self.planner.evaluate(rewritten,binding,pool=required,budget_ms=(deadline-time.monotonic())*1000)
                if time.monotonic()>=deadline:raise ValueError('budget')
                if r.get('candidate') is not None and set(r.get('structured_ids',[]))!=required:raise ValueError('table identity mismatch')
                o.update(intent='schema_table',pool_size=len(found),plans=claims,checks=r.get('checks',{}),candidate=r.get('candidate'),proof_ids=sorted(required),reason=r.get('reason'))
                o['latency_ms']=(time.monotonic()-t)*1000;return o
            o.update(intent=intent,pool_size=len(found),plans={k:{'atom':a,'assertion':v} for k,(a,v) in plans.items()})
            for label,(a,pol) in plans.items():
                rid,r,h,b,bh,w=self.rows[a];key='relationships:'+rid
                if time.monotonic()>=deadline:raise ValueError('budget')
                if key not in available or b not in binding.get('matched_blocks',()) or b in binding.get('mismatched_blocks',()):raise ValueError('missing retrieved or bound evidence')
                if digest(records('relationships')[rid])!=h or digest(blocks()[b])!=bh or w not in blocks()[b]['text']:raise ValueError('integrity')
                if a=='crc_low':
                    from .verified299 import make_claim
                    res=self.planner.v.evaluate(make_claim(self.crc),binding,pool={key},budget_ms=(deadline-time.monotonic())*1000)
                    if res['state']!='PASS':raise ValueError('reviewed CRC proof unavailable')
                elif set(r['source']['pdf_pages'])&issue_pages():raise ValueError('quarantined evidence')
                # Explicit grammar semantics: each atom asserts the source witness;
                # false alternatives contradict it (not absence of an edge).
                state=State.PASS if pol else State.FAIL
                if negative:state=negate(state)
                o['checks'][label]={'state':state.value,'record':key,'block':b,'pdf_pages':r['source']['pdf_pages'],'witness':w,'polarity':pol}
                o['proof_ids'].append(key)
            o['proof_ids']=sorted(set(o['proof_ids']));o['candidate']=verify_options({k:State(v['state']) for k,v in o['checks'].items()},kind)
            if time.monotonic()>=deadline:raise ValueError('budget')
            if o['candidate'] is None:o['reason']='nonunique or invalid selection'
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,RuntimeError) as e:o.update(candidate=None,reason=str(e)[:180])
        o['latency_ms']=(time.monotonic()-t)*1000;return o
