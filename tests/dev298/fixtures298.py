"""Source-led grammar reachability fixtures, not independent QA.
Expected values from pinned reviewed manifest; no new knowledge or holdout reads.
"""
from compiler298 import ALIASES,SCOPES
from verified297 import UNITS
from fractions import Fraction
from decimal import Decimal

def surface(k,v):
    return {'awg':f'AWG {v}','cable_type':f'cáp {v}','cable':f'cáp {v}','rate_kbit_s':f'tốc độ {v} kbit/s','supply_type':f'nguồn kiểu {v}','station_current_ma':f'dòng mỗi trạm {v} mA','total_current_ma':f'tổng dòng {v} mA','area_mm2':f'tiết diện {v} mm²','R_T_ohm':f'R_T = {v} Ω','R_LOAD_ohm':f'R_LOAD = {v} Ω','C_LOAD_pf':f'C_LOAD = {v} pF','VCM_range_v':f'VCM từ -7 đến {v.split("..")[-1]} V','repeater':'không bộ lặp','load_kind':'tải đơn vị','medium':'đôi dây xoắn RS-485','repeaters':'mỗi thiết bị là bộ lặp'}[k]
def fixtures(v):
    out=[]
    for e in v.entries:
        if e['mode']=='edge':continue
        ctx='; '.join(surface(k,x) for k,x in e['context'].items());prop=ALIASES[e['attribute']].split('|')[0];dim=e['dimension'];value=e['value']
        if dim=='literal':a=value;b='Không phải nội dung nguyên văn';word='nguyên văn'
        else:
            u=next(iter(UNITS[dim]));u='' if u=='count' else ' '+u
            if dim.startswith('bipolar_'):a='±'+value+u;b='±'+str(Decimal(value.replace(',','.'))+1)+u
            else:a=value+u;b=str(Decimal(value.replace(',','.'))+1)+u
            word='giá trị'
        if e['scope'].startswith('table '):stem=f"Theo bảng {e['scope'][6:]}, với {e['entity']}"+(f' ({ctx})' if ctx else '')+f', {word} nào đúng của {prop}?'
        else:
            scope=next(k for k,x in SCOPES.items() if x==e['scope']);ctx=scope+('; '+ctx if ctx else '')
            stem=f"Theo giáo trình, với {e['entity']} ({ctx}), nhận định nào đúng về {prop}?"
            if e['mode']=='bound':
                pair={'le':('không vượt quá','lớn hơn'),'lt':('nhỏ hơn','ít nhất'),'ge':('ít nhất','nhỏ hơn')}[e['relation']];b=pair[1]+' '+a;a=pair[0]+' '+a
            else:a='bằng '+a;b='bằng '+b
        out.append(dict(id=f'v298-{len(out)+1:03}',record=e['kind']+':'+e['id'],attribute=e['attribute'],stem=stem,a=a,b=b,blocks=e['source']['block_ids']))
    return out

def raw(c,swap=False,negative=False):
    stem=c['stem'].replace('nào đúng','nào sai') if negative else c['stem'];a,b=(c['b'],c['a']) if swap else (c['a'],c['b'])
    return f'Câu 1. (Chọn 1 đáp án)\n{stem}\nA. {a}\nB. {b}'
