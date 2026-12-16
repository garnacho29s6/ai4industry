"""Bounded transmission timing grammar; exact dimensional comparison.
References: textbook §2.1.2, printed pp.18–19 / PDF pp.33–34.
Serialization follows bit count × bit period; propagation is one-way.
No fixed questions, answers, data values or evaluation IDs.
"""
import re
from decimal import DecimalException
import calc_v211 as g
from canonical_v2253 import safe_matching_view
N=r'\d{1,10}(?:[.,]\d{1,8})?'
RATE=rf'{N}\s*(?:[kMG]?bit/s|[kMG]?bps)'
SPEED=rf'{N}(?:\s*(?:×|\*|·)\s*10\s*\^\s*[+-]?\d{{1,2}}|[eE][+-]?\d{{1,2}})?\s*(?:km/s|m/s)'
DIST=rf'{N}\s*(?:km|m)'
SIZE=r'\d{1,10}\s*(?:bits?|bytes?|octets?)'
TIME=rf'{N}\s*(?:μs|us|ns|ms|s|min|h|giây|phút|giờ)'
def cap(k,p):return f'(?P<{k}>{p})'
def compile_(s):return re.compile(s,re.I)
# The only removable conversion clause is a correct SI identity. No generic deletion.
CONV=r'\s*\(\s*(?:1\s*kbit/s\s*=\s*1000\s*bit/s|1000\s*bit/s\s+mỗi\s+kbit/s)\s*\)'
R=cap('rate',RATE)+f'(?:{CONV})?'
ASK=r'(?:nhận định nào(?: sau đây)? đúng\?|(?:hãy )?tính thời gian (?:phát|truyền)(?: cả| hết| toàn bộ| trọn vẹn)? (?:khung|bức điện)(?: là bao nhiêu)?[?.])'
NO_GAP=r'(?:,?\s*(?:không có khoảng nghỉ|không có khoảng lặng|truyền liên tục))?'
FIELD_TYPES=r'(?:dữ liệu|thông tin hữu ích|phụ trợ|thông tin phụ|kiểm soát|overhead|header|tiêu đề|crc|fcs|trailer|đuôi khung|bit đầu|bit cuối|start|stop|parity)'
FIELD=SIZE+r'\s+'+FIELD_TYPES
PART=cap('fields',FIELD+r'(?:\s*(?:,|và|cộng)\s+'+FIELD+r'){1,7}')
FIELD_RE=compile_(r'('+SIZE+r')\s+('+FIELD_TYPES+r')')
GROUPS={'thông tin hữu ích':'dữ liệu','thông tin phụ':'phụ trợ','kiểm soát':'phụ trợ','overhead':'phụ trợ','tiêu đề':'header','fcs':'crc','đuôi khung':'trailer','start':'bit đầu','stop':'bit cuối'}
def field_bits(text):
    # Entire field list must be consumed, with disjoint named fields.
    parts=re.split(r'\s*(?:,|\bvà\b|\bcộng\b)\s*',text)
    vals={}
    for part in parts:
        m=FIELD_RE.fullmatch(part)
        if not m:raise ValueError('unknown field')
        key=m[2].casefold();key=GROUPS.get(key,key)
        if key in vals:raise ValueError('duplicate field')
        vals[key]=g.quantity(m[1],'bits')
    if 'dữ liệu' not in vals or len(vals)<2 or ('phụ trợ' in vals and len(vals)>2):raise ValueError('overlapping/absent fields')
    return sum(vals.values())
PATTERNS=[
 ('serialization_components',compile_(r'(?:một )?(?:đường truyền|kênh truyền)(?:\s+có tốc độ(?: bit)?\s*(?:=|là)?)?\s*'+R+r'\s+(?:gửi|truyền|phát)\s+(?:một )?(?:khung|bức điện)\s+(?:chứa|gồm|có)\s+'+PART+NO_GAP+r'\s*[.;]\s*'+ASK)),
 ('serialization_components',compile_(r'(?:một )?(?:khung|bức điện)\s+(?:chứa|gồm|có)\s+'+PART+r'\s*[,;]?\s*(?:được )?(?:gửi|truyền|phát)\s+(?:ở|với)\s+tốc độ(?: bit)?\s*(?:=|là)?\s*'+R+NO_GAP+r'\s*[.;]\s*'+ASK)),
 ('serialization_total',compile_(r'(?:một )?(?:đường truyền|kênh truyền)(?:\s+có tốc độ(?: bit)?\s*(?:=|là)?)?\s*'+R+r'\s+(?:gửi|truyền|phát)\s+(?:một )?(?:khung|bức điện)\s+(?:dài|có chiều dài)\s+'+cap('bits',SIZE)+NO_GAP+r'\s*[.;]\s*'+ASK)),
 ('end_to_end',compile_(r'(?:một )?(?:mạng|liên kết|đường truyền)\s+điểm\s*[-–]\s*điểm\s+(?:dài|có chiều dài)\s+'+cap('distance',DIST)+r'\s*[,;]\s*(?:vận tốc|tốc độ) lan truyền(?: tín hiệu)?\s*(?:giả định|là|=)?\s*'+cap('speed',SPEED)+r'\s*[,;]\s*tốc độ (?:truyền )?bit\s*(?:là|=)?\s*'+R+r'\s*[.;]\s*(?:khung|bức điện)\s*(?:dài|có chiều dài)?\s*'+cap('bits',SIZE)+r'\s*[,;]\s*bỏ qua các (?:trễ|độ trễ) khác\s*\.\s*(?:hãy )?(?:tính|xác định)\s+(?:tổng )?thời gian từ (?:khi )?phát bit đầu(?: tiên)? (?:tới|đến) (?:khi )?nhận bit cuối(?: cùng)?\s*[?.]')),
]
TIME_OPTION=compile_(r'(?:tổng thời gian|thời gian (?:phát|truyền)(?: cả| hết| toàn bộ| trọn vẹn)? (?:khung|bức điện))\s*(?:là|=|bằng)\s*('+TIME+r')\s*\.?')
def typed(raw,name):
    # g.quantity's legacy case-folded units are not enough for SI prefix safety.
    unit=re.search(r'[^\W\d_]+(?:/[^\W\d_]+)?$',raw.strip())
    if unit:
        u=unit[0]
        allowed={'rate':{'bit/s','bps','kbit/s','kbps','Mbit/s','Mbps','Gbit/s','Gbps'},
                 'distance':{'m','km'},'speed':{'m/s','km/s'},
                 'serialization':{'s','ms','μs','µs','us','ns','min','h','phút','giờ'}}
        if name in allowed and u not in allowed[name]:raise ValueError('ambiguous unit case')
    return g.quantity(raw,name)

def candidate(q):
    if q.get('description') or q.get('question_type')!='single_choice' or not 2<=len(q.get('options',{}))<=6:return {'status':'unsupported'}
    q=safe_matching_view(q)
    if q is None:return {'status':'unsupported'}
    s=q['question']
    if len(s)>1000:return {'status':'unsupported'}
    try:
        hits=[]
        for rule,p in PATTERNS:
            m=p.fullmatch(s)
            if not m:continue
            d=m.groupdict();rate=typed(d['rate'],'rate')
            bits=g.quantity(d['bits'],'bits') if 'bits' in d else field_bits(d['fields'])
            if rate<=0 or bits<=0:raise ValueError('invalid domain')
            value=bits/rate
            trace=[{'target':'serialization','value':str(value),'bits':str(bits),'rate_bit_s':str(rate),'source':'PDF 33 / printed 18: bit period'}]
            if rule=='end_to_end':
                l=typed(d['distance'],'distance');c=typed(d['speed'],'speed')
                if l<=0 or not 0<c<=300000000:raise ValueError('invalid domain')
                prop=l/c;value+=prop
                trace.append({'target':'propagation','value':str(prop),'source':'PDF 34 / printed 19: one-way propagation'})
            hits.append((rule,value,trace))
        if len(hits)!=1:return {'status':'unsupported'}
        rule,value,trace=hits[0];opts={}
        for key,txt in q['options'].items():
            m=TIME_OPTION.fullmatch(txt);opts[key]=typed(re.sub(r'(?<=\d)\s*giây$',' s',m[1] if m else txt,flags=re.I),'serialization')
        selected=[k for k,v in opts.items() if v==value]
        if len(selected)!=1 or len(set(opts.values()))!=len(opts):return {'status':'ambiguous_or_unmatched'}
        return {'status':'solved','answer':selected[0],'rule':'timing_'+rule+'_v2253','value':str(value),'derivation':trace}
    except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,DecimalException,OverflowError,g.Unresolved):return {'status':'unsupported'}
