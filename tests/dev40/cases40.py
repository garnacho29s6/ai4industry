"""Host-only source-led cases. Generated reachability is not an independent holdout."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'overlay'))
from dev40_visual.planner import VisualPlanner,proposition,stems,rendered_obj

def raw(stem,opts,kind='single_choice'):
    return 'Câu 1. ('+{'single_choice':'Chọn 1 đáp án','multi_answer':'Chọn nhiều đáp án','true_false':'Đúng/sai'}[kind]+')\n'+stem+'\n'+'\n'.join(k+'. '+v for k,v in zip('ABCD',opts))
def tf(stem):return raw(stem,['Đúng','Sai'],'true_false')
def cases():
    m=json.loads((ROOT/'overlay/dev40_visual/review.json').read_text());p=VisualPlanner({'matched_assets':m['assets']});res=[]
    def put(id,q,g,ids,kind='positive'):
        res.append(dict(id=id,raw=q,answer=g,records=ids,suite='visual40',category=kind))
    for rid,r in p.rows.items():
        a=r['asset_id'][4:].replace('_','.');s=proposition(r);put(rid+'-pos',tf(f'Theo Hình {a}, {s}.'),'A',[rid]);put(rid+'-neg',tf(f'Trong Hình {a}, Không đúng rằng ({s}).'),'B',[rid]);
        q=stems(r)
        if q:
            o=rendered_obj(r);pred=r['predicate']
            if pred=='layer':o='lớp '+o;bad='lớp '+str(r['object']%7+1)
            elif pred=='bit_length':bad=str(r['object']+1)+' bit'
            elif pred=='allowed_bit_lengths':bad='11 hoặc 29 bit'
            elif pred=='bit_range':bad='1–64 bit'
            elif pred=='polarity':bad='điện áp âm' if o=='điện áp dương' else 'điện áp dương'
            else:bad='FMS' if o=='FDL' else 'FDL'
            put(rid+'-lookup',raw(f'Theo Hình {a}, {q}?',[bad,o]),'B',[rid])
    # Source-derived arithmetic and cross-field comparisons, no gold provided to runtime.
    for extended in (False,True):
        for n in range(9):
            total=(64 if extended else 44)+n*8
            q=raw(f'Theo Hình 4.11, khung dữ liệu CAN {"mở rộng" if extended else "chuẩn"} có {n} byte dữ liệu, tổng số bit từ SOF đến EOF là bao nhiêu nếu bỏ qua bit nhồi và khoảng cách giữa khung?',[f'{total+3} bit',f'{total} bit',f'{total+1} bit',f'{total+20} bit'])
            put(f'can-calc-{int(extended)}-{n}',q,'B',[f'edge_diagram_{i:03d}' for i in range(71,80)])
    put('hub-ports',raw('Theo Hình 3.28, Hub chuyển từ cổng 2 đến những cổng nào?',['Cổng 2','Cổng 1','Cổng 4','Cổng 6'],'multi_answer'),'BCD',[f'edge_diagram_{i:03d}' for i in range(61,66)])
    put('switch-port',raw('Theo Hình 3.28, Switch chuyển từ cổng 2 đến cổng nào?',['Cổng 1','Cổng 4','Cổng 6']),'B',['edge_diagram_066'])
    put('asic-composite',tf('Theo Hình 3.11, vùng ASIC nét đứt có chứa UART; đồng thời vùng ASIC nét đứt không chứa cách ly.'),'A',['edge_diagram_047','edge_diagram_053'])
    put('osi-multi',raw('Theo Hình 2.16, những nhận định nào đúng?',['lớp vật lý là lớp số 1','Không đúng rằng (lớp mạng là lớp số 3)','lớp vận chuyển là lớp số 4','Không đúng rằng (lớp ứng dụng là lớp số 7)'],'multi_answer'),'AC',['edge_diagram_018','edge_diagram_016','edge_diagram_015','edge_diagram_012'])
    put('can-or',tf('Theo Hình 4.11, Không đúng rằng (khởi đầu khung có độ dài ghi là 1 bit); hoặc trường điều khiển có độ dài ghi là 6 bit.'),'A',['edge_diagram_071','edge_diagram_072'])
    bad=[
      tf('Theo Hình 3.22, driver connects network interface hardware.'),
      tf('Theo Hình 3.22, driver connects operating system.'),
      tf('Theo Hình 2.16, lớp mạng là lớp số 3 trong mọi hệ thống.'),
      tf('Theo Hình 4.11, trường dữ liệu có khoảng độ dài ghi là 0–64 bit; đồng thời mọi độ dài trong khoảng đều hợp lệ.'),
      tf('Theo Hình 3.11, cách ly nối trực tiếp với vi xử lý.'),
      tf('Theo Hình 3.11, UART nối trực tiếp với cách ly.'),
      tf('Theo Hình 3.11, vùng ASIC nét đứt có chứa Timer/Watchdog.'),
      tf('Theo Hình 4.11, trường điều khiển có độ dài ghi là 6 bit; hoặc mệnh đề chưa biết.'),
      tf('Theo Hình 2.16, lớp mạng là lớp số 3; đồng thời lớp mạng là lớp số 3.'),
      tf('Theo Hình 4.12, trường điều khiển có độ dài ghi là 6 bit.'),
      raw('Theo Hình 4.11, trường điều khiển có độ dài ghi là bao nhiêu bit?',['6 bit','06 bit','8 bit']),
      raw('Theo Hình 4.11, khung dữ liệu CAN chuẩn có 9 byte dữ liệu, tổng số bit từ SOF đến EOF là bao nhiêu nếu bỏ qua bit nhồi và khoảng cách giữa khung?',['44 bit','116 bit']),
      raw('Theo Hình 4.11, khung dữ liệu CAN chuẩn có 8 byte dữ liệu, tổng số bit từ SOF đến EOF là bao nhiêu?',['108 bit','128 bit']),
      raw('Theo Hình 3.28, Hub chuyển từ cổng 3 đến những cổng nào?',['Cổng 1','Cổng 4'],'multi_answer'),
      tf('Theo hình ảnh dưới đây, lớp vật lý là lớp số 1.'),
      tf('Theo Hình 2.16, lớp vật lý là lớp số 1 và Hình 4.11.'),
    ]
    for i,q in enumerate(bad):put(f'bad-{i:02d}',q,None,[],'abstain')
    return res

def http_cases(rows):
    # One positive per reviewed figure, plus diverse multi and arithmetic.
    seen=set();ret=[]
    import re
    for c in rows:
        if not c['id'].endswith('-pos'):continue
        a=re.search(r'Hình (\d+\.\d+)',c['raw'])[1]
        if a not in seen:seen.add(a);ret.append(c)
    # Alternate TF polarity to avoid all true labels.
    by={c['id']:c for c in rows};ret=[by[c['id'].replace('-pos','-neg')] if i%2 else c for i,c in enumerate(ret)]
    ret.extend(by[x] for x in ('edge_diagram_072-lookup','hub-ports','osi-multi','can-calc-0-8','can-calc-1-3'))
    return ret
