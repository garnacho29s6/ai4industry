"""Strict live-parser checks, no rewriting of valid FTReady Quick Mode."""
import re

CASES=[
 ('sc Mô hình OSI có bao nhiêu lớp? a, 4; b, 5; c, 6; d, 7','single_choice',{'A':'4','B':'5','C':'6','D':'7'}),
 ('ma Chọn các tốc độ phù hợp? a, 9,6 kbit/s b, 19,2 kbit/s c, 12 Mbit/s d, 100 bit/s','multi_answer',{'A':'9,6 kbit/s','B':'19,2 kbit/s','C':'12 Mbit/s','D':'100 bit/s'}),
 ('tf Đánh giá từng nhận định? a, TCP hướng liên kết b, UDP phi liên kết c, IP bảo đảm truyền tin','true_false',{'A':'TCP hướng liên kết','B':'UDP phi liên kết','C':'IP bảo đảm truyền tin'}),
 ('sc Câu nào đúng? a, A b, B c, C d, D e, E f, F','single_choice',dict(zip('ABCDEF','ABCDEF'))),
 ('tf Truyền thông số sử dụng bit? a, Sai b, Đúng','true_false',{'A':'Sai','B':'Đúng'}),
 ('ma2 Chọn phương án? a, một b, hai c, ba d, bốn','multi_answer',{'A':'một','B':'hai','C':'ba','D':'bốn'}),
]

def probe(parser=None):
    if parser is None:
        from ai4industry.competition import parse_raw as parser
    results=[]
    for raw,kind,options in CASES:
        try:
            q,_=parser(raw)
            ok=q['question_type']==kind and q['options']==options
            if raw.startswith('ma2') and ok:
                from ai4industry.competition import selection_bounds
                ok=selection_bounds(q['question'],q['options'])==(2,2)
            results.append({'raw':raw,'expected_type':kind,'passed':ok,'required':not raw.startswith('ma2 '),'parsed':q})
        except Exception as e:results.append({'raw':raw,'expected_type':kind,'passed':False,'required':not raw.startswith('ma2 '),'error':str(e)})
    return results

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--require',action='store_true');a=p.parse_args();rows=probe();a.out.write_text(json.dumps(rows,ensure_ascii=False,indent=2));print('Quick exact type/options:',sum(r['passed'] for r in rows),'/',len(rows),flush=True)
    if a.require and not all(r['passed'] for r in rows if r['required']):raise SystemExit('Quick contract mismatch: inspect report before competition')
