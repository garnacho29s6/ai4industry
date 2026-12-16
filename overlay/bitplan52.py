"""Composable source-scoped bit transformations and independent option proofs.
Every clause is consumed by a finite grammar. Unknown is distinct from false.
The executor is injected by planner52 and validates all formula/source conditions.
"""
import re
from fractions import Fraction as F
from canonical_v2253 import matching_text
from fullbook.compiler.constraints import State,all_of
from fullbook.compiler.matching import verify_options

def lit(s):return '(?i:'+s+')'
B=r'[01]{1,256}'; N=r'[0-9]{1,4}'; ID=r'[A-Za-z][A-Za-z0-9]{0,7}'

def poly(s):
    # A literal GF(2) polynomial only. No eval, no symbolic user code.
    terms=re.split(r'\s*\+\s*',s.strip());out=set()
    for t in terms:
        m=re.fullmatch(r'x\^([0-9]{1,2})',t)
        n=int(m[1]) if m else 1 if t=='x' else 0 if t=='1' else None
        if n is None or n in out or n>32:raise ValueError('polynomial syntax')
        out.add(n)
    if not out or 0 not in out or max(out)<1:raise ValueError('polynomial domain')
    return ''.join('1' if i in out else '0' for i in range(max(out),-1,-1))

class Bits:
    def __init__(self,data,executor):
        if not re.fullmatch(B,data):raise ValueError('source bit sequence')
        self.e=executor;self.data=data;self.original=data;self.values={'source_length':(F(len(data)),'count')};self.seen=set()
    def once(self,key):
        if key in self.seen:raise ValueError('duplicate operation')
        self.seen.add(key)
    def parity(self,even):
        self.once('parity');fid='parity_even' if even else 'parity_odd'
        p=self.e.call(fid,{'data':self.data},(fid+(':'+('even_parity' if even else 'odd_parity')),))
        self.values['parity_bit']=(F(p),'count');self.data+=str(p);self.values['parity_length']=(F(len(self.data)),'count')
    def stuff(self,n):
        self.once('stuff')
        if not 1<=n<=32:raise ValueError('stuff threshold')
        before=self.data;self.data=self.e.call('stuff_ones',{'data':before,'threshold':n},('stuff_ones:generic_ones_stuffing','stuff_ones:payload_region'))
        self.values['stuffed_length']=(F(len(self.data)),'count');self.values['stuff_count']=(F(len(self.data)-len(before)),'count')
    def crc(self,g):
        self.once('crc');r=self.e.call('crc_gf2',{'data':self.data,'generator':g},('crc_gf2:generic_crc_division',))
        if len(r)!=len(g)-1:raise ValueError('crc width')
        self.values['crc_remainder']=(r,'bits');self.data+=r
    def frame(self,head,tail):
        self.once('frame')
        # Explicit framing bits, no implied protocol or width. Only use declared bits.
        if head!='0' or tail!='1':raise ValueError('start/stop polarity')
        # Generic declared concatenation; source UART field model, not a claim of UART compliance.
        r=self.e.source('uart_length');self.data=head+self.data+tail
        self.e.steps.append({'formula':'uart_length','operation':'explicit_bit_concatenation_only','args':{'start':head,'stop':tail},'source':r['source'],'value':len(self.data)})
    def finish(self):
        self.values.update(final_length=(F(len(self.data)),'count'),final_ones=(F(self.data.count('1')),'count'),final_word=(self.data,'bits'))
        return self.values

# Clause grammar for named, explicitly chained parity and CRC calculations.
# Names, bit counts and generator representations are cross-checked, not ignored.
INIT=re.compile(lit(r'cho\s+chuỗi (?:thông tin|dữ liệu|bit) nguồn\s+')+r'(?P<n>'+N+r')'+lit(r'\s+bit\s+')+r'(?P<name>'+ID+r')\s*=\s*(?P<data>'+B+r')')
PAR=re.compile(lit(r'(?:nếu\s+)?(?:bổ sung|thêm|gắn)\s+(?:1\s+)?bit parity\s+(?P<parity>chẵn|lẻ)\s+vào cuối\s+')+r'(?P<source>'+ID+r')'+lit(r'\s+để tạo chuỗi\s+')+r'(?P<n>'+N+r')'+lit(r'\s+bit\s+')+r'(?P<dest>'+ID+r')')
CRC=re.compile(lit(r'(?:sau đó\s+)?dùng\s+')+r'(?P<name>'+ID+r')'+lit(r'\s+làm đầu vào cho (?:phương pháp\s+)?CRC\s+với đa thức (?:phát|sinh)\s+')+r'(?P<gname>'+ID+r')\s*=\s*(?P<poly>[x0-9^+ ]{1,160})'+lit(r'\s*\(nhị phân\s+')+r'(?P<binary>'+B+r')\)')
REMAINDER=re.compile(lit(r'phần dư\s+')+r'(?P<name>'+ID+r')\s*\((?P<n>'+N+r')'+lit(r'\s+bit\)\s+(?:thu được\s+)?(?:bằng|là)\s+')+r'(?P<value>'+B+r')')
ONES=re.compile(lit(r'tổng số bit 1 trong (?:dãy|bức điện) gửi đi(?: cuối cùng)?\s+')+r'(?P<name>'+ID+r')\s*=\s*P\s*\+\s*(?P<r>'+ID+r')\s*\((?P<n>'+N+r')'+lit(r'\s+bit\)\s+(?:bằng|là)\s+')+r'(?P<value>'+N+r')')

def named_crc_tf(stem,e):
    s=re.sub(r'(?i)^khẳng định sau đúng hay sai\s*:\s*','',stem).rstrip('.').strip()
    parts=re.split(r'\.\s+|;\s+|,\s+(?=sau đó\b|thì\b)',s,flags=re.I)
    if len(parts)!=4:return None
    a,b,c=INIT.fullmatch(parts[0]),PAR.fullmatch(parts[1]),CRC.fullmatch(parts[2])
    if not (a and b and c):return None
    if len(a['data'])!=int(a['n']) or b['source']!=a['name'] or c['name']!=b['dest'] or a['name']==b['dest']:raise ValueError('sequence scope')
    g=poly(c['poly']);
    if g!=c['binary']:raise ValueError('generator disagreement')
    seq=Bits(a['data'],e);seq.parity(b['parity'].casefold()=='chẵn')
    if len(seq.data)!=int(b['n']):raise ValueError('parity count')
    seq.crc(g);v=seq.finish();claims=re.split(r'\s+và\s+',re.sub(r'(?i)^thì\s+','',parts[3]))
    if len(claims)!=2:return None
    r,o=REMAINDER.fullmatch(claims[0]),ONES.fullmatch(claims[1])
    if not (r and o):return None
    if o['r']!=r['name'] or int(r['n'])!=len(g)-1 or len(r['value'])!=int(r['n']) or int(o['n'])!=len(seq.data):raise ValueError('claim shape')
    checks=[r['value']==v['crc_remainder'][0],F(o['value'])==v['final_ones'][0]]
    return ('A' if all(checks) else 'B',{'A':State.PASS if all(checks) else State.FAIL,'B':State.FAIL if all(checks) else State.PASS},v,'named_bit_chain')

# Entire shared rule, including the declared sender and receiver algorithms.
RULE=re.compile(lit(r'(?:một\s+)?giao thức sử dụng quy tắc nhồi bit(?: ở mục [0-9.]+)?\s+với ngưỡng\s+n\s*=\s*')+r'(?P<n>'+N+r')'+lit(r'\s*\(khi gửi, nếu có\s+')+r'(?P<a>'+N+r')'+lit(r'\s+bit 1 liên tiếp thì chèn thêm 1 bit 0 ngay sau đó; khi nhận, nếu sau\s+')+r'(?P<b>'+N+r')'+lit(r'\s+bit 1 liên tiếp là 0 thì tách bỏ bit 0 đó, còn nếu là 1 thì báo lỗi\)\.\s*(?:những|các) nhận định nào sau đây đúng\?'))
STUFF_CLAIM=re.compile(lit(r'dãy nguồn\s+')+r'(?P<data>'+B+r')\s*\((?P<n>'+N+r')'+lit(r'\s+bit\)\s+sau khi (?:thực hiện\s+)?nhồi bit sẽ trở thành dãy truyền đi dài\s+')+r'(?P<m>'+N+r')'+lit(r'\s+bit là\s+')+r'(?P<out>'+B+r')')
DESTUFF_CLAIM=re.compile(lit(r'nếu bên nhận thu được dãy hợp lệ\s+')+r'(?P<data>'+B+r')'+lit(r'\s*,\s*dãy thông tin nguồn khôi phục sau khi tách bit là\s+')+r'(?P<out>'+B+r')')
INVALID_CLAIM=re.compile(lit(r'nếu bên nhận thu được dãy\s+')+r'(?P<data>'+B+r')'+lit(r'\s*,\s*bộ giải mã phát hiện dữ liệu chắc chắn bị lỗi vì xuất hiện\s+')+r'(?P<n>'+N+r')'+lit(r'\s+bit 1 liên tiếp'))
INVARIANT_CLAIM=re.compile(lit(r'trong mọi dãy bit truyền đi hợp lệ theo quy tắc này, không thể xuất hiện liên tiếp\s+')+r'(?P<n>'+N+r')'+lit(r'\s+bit 1 liền nhau'))

def stuff_options(stem,opts,e):
    m=RULE.fullmatch(stem)
    if not m:return None
    n=int(m['n']);
    if not 1<=n<=32 or int(m['a'])!=n or int(m['b'])!=n:raise ValueError('rule conflict')
    states={};proofs={};
    for k,text in opts.items():
        s=matching_text(text).rstrip('.').strip();before=len(e.steps);matched=None;truth=None
        if (a:=STUFF_CLAIM.fullmatch(s)):
            matched='encode';out=e.call('stuff_ones',{'data':a['data'],'threshold':n},('stuff_ones:generic_ones_stuffing','stuff_ones:payload_region'))
            truth=len(a['data'])==int(a['n']) and len(out)==int(a['m']) and out==a['out']
        elif (a:=DESTUFF_CLAIM.fullmatch(s)):
            matched='decode'
            try:out=e.call('destuff_ones',{'data':a['data'],'threshold':n},('destuff_ones:generic_ones_stuffing','destuff_ones:payload_region'))
            except ValueError:out=None
            # A malformed wire sequence has unknown original data, not proof of an alternative.
            truth=None if out is None else out==a['out']
        elif (a:=INVALID_CLAIM.fullmatch(s)):
            matched='invalid_run';run=int(a['n']);truth=run>n and '1'*run in a['data'];e.derived('stuff_ones','forbidden_run_witness',{'threshold':n,'wire':a['data'],'run':run},truth,('stuff_ones:generic_ones_stuffing','stuff_ones:payload_region'))
        elif (a:=INVARIANT_CLAIM.fullmatch(s)):
            matched='invariant';run=int(a['n']);truth=run>n;e.derived('stuff_ones','maximum_run_invariant',{'threshold':n,'run':run},truth,('stuff_ones:generic_ones_stuffing','stuff_ones:payload_region'))
        states[k]=State.UNKNOWN if truth is None else State.PASS if truth else State.FAIL
        proofs[k]={'operation':matched,'state':states[k].value,'steps':e.steps[before:]}
    v=verify_options(states,'multi_answer');return (''.join(v) if v else None,states,proofs,'stuffing_option_proof')
