"""Full-consumption Vietnamese grammar for reviewed table lookups and scoped bounds.
No inferred conditions, no approximate attribute links. Unsupported wording -> abstain.
"""
import re,time,unicodedata
from fractions import Fraction
from sample_parser import split_sample
from .verified297 import UNITS,parse,key
from .hybrid298 import ProofBridge

# Exact full attribute phrases, not substrings; no numeric fact values here.
ALIASES={
'wire cross section':'tiết diện dây|tiết diện lõi dây', 'wire diameter':'đường kính dây', 'wire resistance per length':'điện trở trên đơn vị chiều dài',
'wire gauge':'cỡ dây awg', 'cable description':'loại cấu tạo cáp', 'cable length limit':'chiều dài cáp tối đa', 'segment length limit':'chiều dài đoạn mạng tối đa',
'load capacitance limit':'điện dung tải tối đa', 'logic 1 threshold printed minimum':'ngưỡng logic 1 ở cột tối thiểu',
'open circuit output voltage printed maximum':'điện áp ngõ ra hở mạch ở cột tối đa', 'open circuit output voltage printed minimum':'điện áp ngõ ra hở mạch ở cột tối thiểu',
'loaded output voltage printed minimum':'điện áp ngõ ra có tải ở cột tối thiểu', 'loaded output voltage printed maximum':'điện áp ngõ ra có tải ở cột tối đa',
'short circuit output current printed maximum':'dòng ngõ ra ngắn mạch ở cột tối đa', 'output transition time printed maximum':'thời gian quá độ ngõ ra ở cột tối đa',
'output common mode voltage printed maximum':'điện áp chế độ chung ngõ ra ở cột tối đa', 'input sensitivity printed maximum':'độ nhạy đầu vào ở cột tối đa',
'printed transmission mode':'chế độ truyền', 'printed encoding':'mã hóa', 'printed bit rate':'tốc độ bit', 'printed cable description':'cấu tạo cáp',
'printed remote power':'cấp nguồn từ xa', 'printed explosion protection':'bảo vệ chống nổ', 'printed topology':'cấu trúc mạng', 'printed segment station limit':'số trạm tối đa mỗi đoạn',
'printed network station limit':'số trạm tối đa toàn mạng','printed repeater limit':'số bộ lặp tối đa',
'intrinsic safety marking':'ký hiệu an toàn riêng','supply voltage':'điện áp nguồn','current limit':'dòng điện tối đa của nguồn','printed power':'công suất ghi trong bảng',
'printed station count':'số trạm ghi trong bảng','total current limit':'tổng dòng tối đa',
'network station count':'số trạm toàn mạng','drop line length':'chiều dài nhánh rẽ','segment unit load':'tổng tải đơn vị của đoạn',
'referenced bit rate':'tốc độ bit trong ví dụ','device separation':'khoảng cách giữa hai thiết bị','network length':'tổng chiều dài mạng','slave count':'số trạm tớ',
'nominal rate':'tốc độ danh định','interframe silence':'khoảng lặng giữa hai khung','segment station count':'số trạm mỗi đoạn',
}
# Entire scope phrases must be explicitly present; no defaults from retrieval.
SCOPES={'mạng':'book network','tuyến chính và nhánh rẽ':'book trunk/drop','mạng as-i cổ điển':'book classic AS-i','rtu theo giáo trình':'book RTU','đoạn mạng không bộ lặp':'book segment without repeater','mạng nhiều điểm':'book multipoint','ví dụ đôi dây xoắn':'book twisted pair example','vòng đôi dây xoắn':'book twisted pair ring'}
ENTITY=['Foundation Fieldbus','IEC 1158-2','Modbus RTU','PROFIBUS','DeviceNet','INTERBUS','RS-232','RS-422','RS-485','AS-i','MBP','STP']
DEC=r'[0-9]{1,8}(?:[.,][0-9]{1,8})?'
def text(s):return ' '.join(unicodedata.normalize('NFC',s).strip().split())
def norm(s):return text(s).casefold()

def context(s):
    if not s:return {}
    out={}
    patterns=[(r'awg (\d+)','awg',None),(r'cáp (a|b|c|d)','cable_type',str.upper),(r'cáp stp a','cable',lambda _: 'STP A'),
     (r'tốc độ ('+DEC+r') kbit/s','rate_kbit_s',None),(r'nguồn kiểu (i|ii|iii|iv)','supply_type',str.upper),
     (r'dòng mỗi trạm ('+DEC+r') ma','station_current_ma',None),(r'tổng dòng ('+DEC+r') ma','total_current_ma',None),(r'tiết diện ('+DEC+r') mm²','area_mm2',None),
     (r'r_t = (\d+) ω','R_T_ohm',None),(r'r_load = (\d+) ω','R_LOAD_ohm',None),(r'c_load = (\d+) pf','C_LOAD_pf',None),
     (r'vcm từ [-−]7 đến (7|12) v','VCM_range_v',lambda v:'-7..'+v),
     (r'không bộ lặp','repeater',lambda _:'none'),(r'tải đơn vị','load_kind',lambda _:'unit load'),(r'đôi dây xoắn rs-485','medium',lambda _:'twisted pair RS-485'),(r'mỗi thiết bị là bộ lặp','repeaters',lambda _:'each device')]
    for frag in s.split(';'):
        hits=[]
        for pat,k,f in patterns:
            m=re.fullmatch(pat,norm(frag))
            if m:
                v=m[1] if m.lastindex else ''
                if f:v=f(v)
                else:
                    v=v.replace(',','.');v=v.rstrip('0').rstrip('.') if '.' in v else v
                hits.append((k,v))
        if len(hits)!=1 or hits[0][0] in out:raise ValueError('unsupported or duplicate context fragment')
        k,v=hits[0];out[k]=v
    return out

OP={'bằng':'eq','khác':'ne','nhỏ hơn':'lt','lớn hơn':'gt','không vượt quá':'le','ít nhất':'ge','tối đa':'le','tối thiểu':'ge'}

def option_value(s,dim,attribute):
    s=text(s).replace('−','-')
    if dim=='literal':return s,None
    aliases={'% chu kỳ bit':'percent_bit_time','chu kỳ bit':'bit_time','thời gian ký tự':'character_time','tải đơn vị':'tải đơn vị'}
    if attribute=='wire gauge':aliases['awg']='count'
    elif attribute=='printed repeater limit':aliases['bộ lặp']='count'
    elif attribute=='slave count':aliases['trạm tớ']='count'
    elif 'station' in attribute:aliases['trạm']='count'
    # Only dimension-valid aliases, then parse canonical exact numeric representation.
    m=re.fullmatch(r'([±+-]?'+DEC+r')(?: (.+))?',s)
    if not m:raise ValueError('quantity syntax')
    v,u=m.groups();u=aliases.get(u.casefold(),u) if u else ('count' if dim=='count' else None)
    parse(dim,v,u);return v,u

class Compiler:
    def __init__(self,v=None):self.bridge=ProofBridge(v);self.v=self.bridge.v
    def compile(self,raw):
        if type(raw)is not str or len(raw)>2200:raise ValueError('input')
        item=split_sample(raw)
        if item is None:raise ValueError('question shape')
        (_,kind),stem,opts=item
        if kind not in ('single_choice','multi_answer') or len(opts)>4:raise ValueError('unsupported question type')
        en='|'.join(re.escape(e) for e in ENTITY)
        s=text(stem)
        # Reported table value is never interpreted as a universal physical bound.
        m=re.fullmatch(r'Theo bảng (\d\.\d), với ('+en+r')(?: \(([^()]+)\))?, (giá trị|nguyên văn) nào (đúng|sai) của (.+)\?',s,re.I)
        if m:
            table,entity,ctx,wording,pol,prop=m.groups();scope='table '+table;mode='reported';ctx=context(ctx)
        else:
            m=re.fullmatch(r'Theo giáo trình, với ('+en+r') \(([^()]+)\), nhận định nào (đúng|sai) về (.+)\?',s,re.I)
            if not m:raise ValueError('unsupported intent')
            entity,ctx,pol,prop=m.groups();wording=None;scopefrag,*rest=ctx.split(';');scope=SCOPES.get(norm(scopefrag));ctx=context(';'.join(rest));mode=None
            if not scope:raise ValueError('explicit scope required')
        entity=next(e for e in ENTITY if norm(e)==norm(entity));prop=norm(prop)
        attrs=[a for a,ss in ALIASES.items() if prop in [norm(v) for v in ss.split('|')]]
        if len(attrs)!=1:raise ValueError('unknown or ambiguous full property')
        es=self.v.index.get(key(entity,attrs[0],scope,ctx),[])
        if len(es)!=1:raise ValueError('unresolved context or scope')
        e=es[0];dim=e['dimension']
        if mode=='reported' and e['mode']!='reported' or e['mode']=='edge':raise ValueError('mode mismatch')
        if (dim=='literal')!=(wording is not None and wording.casefold()=='nguyên văn'):raise ValueError('literal lookup requires explicit verbatim wording')
        claims={};seen=set()
        for label,opt in opts.items():
            if mode=='reported':op='eq';value=opt
            else:
                mm=re.fullmatch(r'('+'|'.join(sorted(OP,key=len,reverse=True))+r') (.+)',text(opt),re.I)
                if not mm:raise ValueError('explicit operator required')
                op=OP[mm[1].casefold()];value=mm[2]
            v,u=option_value(value,dim,attrs[0]);identity=(op,parse(dim,v,u))
            if identity in seen:raise ValueError('equivalent duplicate options')
            seen.add(identity);claims[label]={'entity':entity,'attribute':attrs[0],'scope':scope,'context':ctx,'dimension':dim,'mode':e['mode'],'op':op,'value':v,'unit':u}
        # Navigation query is solely stem (no option numbers); exact context from stem.
        return claims,kind,pol.casefold()=='sai',s
    def evaluate(self,raw,binding,pool=None,budget_ms=200):
        t=time.monotonic()
        try:
            c,k,n,q=self.compile(raw);r=self.bridge.plan(c,binding,pool,k,n,budget_ms-(time.monotonic()-t)*1000);r['compiled_claims']=c;r['query']=q
        except (ValueError,TypeError,KeyError,AttributeError) as e:r={'candidate':None,'reason':str(e)[:180],'checks':{},'automatic_answer_allowed':False}
        r['latency_ms']=(time.monotonic()-t)*1000
        if r['latency_ms']>=budget_ms:r.update(candidate=None,reason='budget')
        return r
