"""Conservative explicit-data arithmetic. Exact units/option match or abstain.
General arithmetic only; no benchmark-specific text/IDs or expected answers.
"""
import re,unicodedata
from fractions import Fraction as F
from decimal import DecimalException
import calc_v211 as g
from knowledge_engine import number
from knowledge_v214 import clean_stem
N=r'\d{1,3}(?:\.\d{3}){2,3}|\d{1,12}(?:[.,]\d{1,9})?'
RATE=r'(?:'+N+r')\s*(?:[kMG]?bit/s|[kMG]?bps)'
LENGTH=r'(?:'+N+r')\s*(?:km|m)'
SPEED=r'(?:'+N+r')\s*(?:km/s|m/s)'
def unique(pattern,s):
    hits=list(re.finditer(pattern,s,re.I))
    if len(hits)!=1:raise ValueError('ambiguous data')
    return hits[0]
def quant(raw,target):
    # Strip unambiguous grouped thousands before the legacy quantity tokenizer.
    raw=re.sub(r'(?<![\d.])(\d{1,3}(?:\.\d{3}){2,3})(?![\d.])',lambda m:m[1].replace('.',''),raw)
    return g.quantity(raw,target)
def exact_options(q,value,target):
    opts={k:quant(re.sub(r'(?i)microgiây','μs',v),target) for k,v in q['options'].items()}
    hits=[k for k,v in opts.items() if v==value]
    if len(hits)!=1 or len(set(opts.values()))!=len(opts):return None
    return hits[0]
def result(answer,rule,value):
    if not answer:return {'status':'ambiguous_or_unmatched'}
    return {'status':'solved','answer':answer,'rule':'explicit_arithmetic_v224','value':str(value),'derivation':[{'target':rule,'value':str(value),'source':'explicit givens + exact arithmetic; no external defaults'}]}
def crc_remainder(p,poly):
    if not 2<=len(poly)<=32 or poly[0]!='1' or poly[-1]!='1' or len(p)>512 or len(p)<len(poly):raise ValueError('invalid polynomial')
    n=int(p,2);d=int(poly,2)
    while n.bit_length()>=d.bit_length():n^=d<<(n.bit_length()-d.bit_length())
    return format(n,'0'+str(len(poly)-1)+'b')
def candidate(q):
    if q.get('description') or q.get('question_type')!='single_choice' or not 2<=len(q.get('options',{}))<=6:return {'status':'unsupported'}
    s=unicodedata.normalize('NFC',clean_stem(q['question'])).strip().replace('µ','μ')
    if len(s)>800 or re.search(r'(?i)\b(?:theo hình|trong hình|theo bảng|quan sát|câu trên|câu trước)\b',s):return {'status':'unsupported'}
    try:
        # CRC: require explicit G, source I and padded dividend P; validate padding.
        if re.search(r'\bCRC\b',s,re.I) and re.search(r'phần dư|số dư',s,re.I) and re.search(r'\bXOR\b',s,re.I):
            poly=unique(r'\bG\s*=\s*([01]{2,32})(?![\d^])',s)[1]
            i=unique(r'\bI\s*=\s*([01]{1,480})(?!\d)',s)[1];p=unique(r'\bP\s*=\s*([01]{2,512})(?!\d)',s)[1]
            if p!=i+'0'*(len(poly)-1):return {'status':'inconsistent_givens'}
            # If symbolic polynomial is also stated, check it, not just binary.
            symbolic=re.search(r'\((x\^\d+(?:\s*\+\s*(?:x(?:\^\d+)?|1))+)\)',s,re.I)
            if symbolic:
                powers=[0 if z.strip()=='1' else 1 if z.strip().lower()=='x' else int(z.split('^')[1]) for z in symbolic[1].lower().split('+')]
                if len(set(powers))!=len(powers) or max(powers)>31 or sum(1<<k for k in powers)!=int(poly,2):return {'status':'inconsistent_givens'}
            r=crc_remainder(p,poly);opts={k:v.strip() for k,v in q['options'].items()}
            if not all(re.fullmatch('[01]{'+str(len(poly)-1)+'}',v) for v in opts.values()):return {'status':'unsupported'}
            hits=[k for k,v in opts.items() if v==r];return result(hits[0] if len(hits)==1 and len(set(opts.values()))==len(opts) else None,'crc_gf2',r)
        # Common-mode voltage, only when all three named components are given.
        if re.search(r'điện áp chế độ chung\s+V_CM[^?]*bao nhiêu',s,re.I) and re.search(r'truyền dẫn chênh lệch đối xứng',s,re.I):
            from calc_formula_review import val
            pattern=r'([+-]?\d{1,6}(?:[.,]\d{1,6})?\s*(?:mV|V))'
            values=[val(unique(r'\b'+name+r'\s*=\s*'+pattern,s)[1],'voltage') for name in ('V_OS','V_NOISE','V_GPD')]
            value=sum(values,F(0));opts={k:val(v,'voltage') for k,v in q['options'].items()};hits=[k for k,v in opts.items() if v==value]
            r=result(hits[0] if len(hits)==1 and len(set(opts.values()))==len(opts) else None,'common_mode',value)
            if r['status']=='solved':
                from pathlib import Path
                import json
                r['derivation'][0]['source']=next(x['source'] for x in json.loads(Path(__file__).with_name('verified_formulas.json').read_text()) if x['id']=='common_mode')
            return r
        # CSMA collision bound explicitly provided by the question itself.
        if re.search(r'CSMA/CD',s,re.I) and re.search(r'(?:chiều dài|số bit) (?:tối thiểu|nhỏ nhất)[^?]*lớn hơn bao nhiêu bit',s,re.I):
            factor=unique(r'l\s*[·×*]\s*v\s*<\s*('+N+r')\s*[·×*]\s*n',s)[1]
            factor=F(number(factor));distance=quant(unique(r'\bl\s*=\s*('+LENGTH+r')\b',s)[1],'distance');rate=quant(unique(r'\bv\s*=\s*('+RATE+r')\b',s)[1],'rate')
            if min(factor,distance,rate)<=0:return {'status':'invalid_domain'}
            value=distance*rate/factor;return result(exact_options(q,value,'bits'),'strict_collision_boundary',value)
        # Linear conversion requires an explicitly linear transfer and named ranges.
        if re.search(r'tuyến tính',s,re.I) and re.search(r'áp suất bao nhiêu bar',s,re.I):
            current=unique(r'(\d+(?:[.,]\d+)?)\s*[-–]\s*(\d+(?:[.,]\d+)?)\s*mA',s)
            pressure=unique(r'dải\s+(\d+(?:[.,]\d+)?)\s*[-–]\s*(\d+(?:[.,]\d+)?)\s*bar',s)
            actual=unique(r'(?:giá trị|dòng điện)\s+(\d+(?:[.,]\d+)?)\s*mA',s)[1]
            f=lambda x:F(x.replace(',','.'));lo,hi=map(f,current.groups());a,b=map(f,pressure.groups());i=f(actual)
            if not lo<=i<=hi or hi<=lo or b<=a:return {'status':'invalid_domain'}
            value=a+(i-lo)*(b-a)/(hi-lo);opts={k:f(re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*bar\s*',v,re.I)[1]) for k,v in q['options'].items()};hits=[k for k,v in opts.items() if v==value]
            return result(hits[0] if len(hits)==1 and len(set(opts.values()))==len(opts) else None,'linear_range',value)
        # Transmission time, explicitly total frame bit count. Avoid implicit framing/retries/propagation.
        if re.search(r'thời gian (?:truyền|phát)(?: hết| trọn vẹn| toàn bộ)?\s+(?:bức điện|khung)',s,re.I) and not re.search(r'nhồi|UART|parity|chờ|khoảng lặng|lan truyền|mỗi|chu kỳ|phản ứng|không tính|bỏ qua|gồm:',s,re.I):
            rate=quant(unique(r'(?<![\d.,])('+RATE+r')\b',s)[1],'rate')
            m=unique(r'(?:bức điện|khung)\s+(?:dài|có chiều dài)\s+(\d+)\s*(bit|byte)(?:\s*\((\d+)\s*bit\))?',s)
            bits=int(m[1])*(8 if m[2].lower()=='byte' else 1)
            if m[3] and int(m[3])!=bits:return {'status':'inconsistent_givens'}
            if re.match(r'\s*\([^)]*\d+\s*(?:bit|byte)\b',s[m.end():],re.I):return {'status':'inconsistent_givens'}
            if bits<=0 or rate<=0:return {'status':'invalid_domain'}
            value=F(bits)/rate;return result(exact_options(q,value,'serialization'),'serialization',value)
        # Explicit one-way propagation speed, length and stated multiplier on bit time.
        if re.search(r'tốc độ truyền tối đa',s,re.I) and re.search(r'T_B\s*(?:>=|≥)\s*\d+\s*[·×*]\s*T_S',s,re.I) and not re.search(r'hai chiều|khứ hồi',s,re.I):
            l=quant(unique(r'(?:\bl\s*=\s*|\bdài\s+)('+LENGTH+r')\b',s)[1],'distance')
            v=quant(unique(r'(?:tốc độ|vận tốc) lan truyền(?: tín hiệu)?\s*(?:là\s*|=\s*)?('+SPEED+r')\b',s)[1],'speed')
            mul=int(unique(r'T_B\s*(?:>=|≥)\s*(\d+)\s*[·×*]\s*T_S',s)[1]);value=v/(l*mul)
            if min(l,v,mul)<=0:return {'status':'invalid_domain'}
            return result(exact_options(q,value,'rate'),'bit_time_constraint',value)
        # Explicit list of every frame field (no inferred overhead). Parse all entries.
        if re.search(r'tổng số bit (?:của|trong) (?:khung|bức điện)',s,re.I) and re.search(r'gồm\s*:',s,re.I) and not re.search(r'ước tính|khoảng trống.*tính cả|bit nhồi.*tính cả',s,re.I):
            listing=unique(r'gồm\s*:\s*([^?]+?)\.\s*Tổng số bit',s)[1]
            parts=re.split(r',\s*|\s+và\s+',listing);vals=[]
            for part in parts:
                m=re.fullmatch(r'\s*(\d+)\s*(bit|byte)\s+[\wÀ-ỹ][\wÀ-ỹ /_-]*\s*',part,re.I)
                if not m:return {'status':'unsupported'}
                vals.append(int(m[1])*(8 if m[2].lower()=='byte' else 1))
            if not 2<=len(vals)<=20 or sum(vals)<=0:return {'status':'unsupported'}
            value=F(sum(vals));return result(exact_options(q,value,'bits'),'explicit_field_sum',value)
    except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,OverflowError,DecimalException,g.Unresolved):return {'status':'unsupported'}
    return {'status':'unsupported'}
