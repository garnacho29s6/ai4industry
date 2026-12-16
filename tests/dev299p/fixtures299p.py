"""Generated source reachability probes, not independent evaluation."""
from decimal import Decimal
from language299p import TABLES,ATTR,SCOPED,EDGES
from verified299 import SCALES

def fixtures(v):
    out=[]
    for e in v.entries:
        if e['kind']!='facts':continue
        prop=ATTR[e['attribute']].split('|')[0];mode=e['mode'];dim=e['dimension'];val=e['value'];unit=next(iter(SCALES[dim])) if dim!='literal' else ''
        unit='' if unit=='count' else ' '+unit
        if e['scope'].startswith('printed table_'):
            table=next(k for k,(s,c) in TABLES.items() if s==e['scope'] and c==e['conditions']);word='nguyên văn' if dim=='literal' else 'giá trị'
            stem=f"Theo bảng {table}, với {e['entity']}, {word} nào đúng của {prop}?"
        else:
            phrase=next(p for ent,p,s,c,m in SCOPED if (ent,s,c,m)==(e['entity'],e['scope'],e['conditions'],mode));stem=f"Theo giáo trình, xét {e['entity']} ({phrase}), nhận định nào đúng về {prop}?"
        if dim=='literal':
            a,b=('byte thấp trước byte cao','byte cao trước byte thấp') if mode=='literal' else (val,'Không phải nội dung nguyên văn')
        elif mode=='domain':
            a=val[1]+unit+' thuộc miền cho phép';b=str(Decimal(val[1])+1)+unit+' thuộc miền cho phép'
        elif mode=='bound':
            a,b={'ge':('ít nhất','nhỏ hơn'),'le':('không vượt quá','lớn hơn')}[e['relation']];a+=' '+val+unit;b+=' '+val+unit
        elif mode in ('exact','example'):
            a='bằng '+val+unit;b='bằng '+str(Decimal(val)+1)+unit
        else:a=val+unit;b=str(Decimal(val)+1)+unit
        out.append({'id':'p299-f%02d'%(len(out)+1),'record':'facts:'+e['id'],'stem':stem,'a':a,'b':b,'blocks':e['source']['block_ids'],'attribute':e['attribute']})
    return out

def raw(c,swap=False,negative=False):
    s=c['stem'].replace('nào đúng','nào sai') if negative else c['stem'];a,b=(c['b'],c['a']) if swap else (c['a'],c['b']);return f'Câu 1. (Chọn 1 đáp án)\n{s}\nA. {a}\nB. {b}'

def tf(s):return 'Câu 1. (Đúng/sai)\nTheo giáo trình, xét mệnh đề: '+s+'?\nA. Đúng\nB. Sai'
def logic_options(opts,negative=False,multi=False):
    return 'Câu 1. ('+('Chọn nhiều đáp án' if multi else 'Chọn 1 đáp án')+')\nTheo giáo trình, nhận định nào '+('sai' if negative else 'đúng')+' về các quan hệ đã nêu?\n'+'\n'.join(f'{k}. {v}' for k,v in zip('ABCD',opts))
