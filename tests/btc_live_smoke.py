"""Live candidate smoke: original vs BTC copy for three types; no tuning."""
import argparse,json,time,urllib.request,urllib.error
p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:9010');a=p.parse_args();url=a.url.rstrip('/')
def call(path,body=None):
    data=json.dumps(body,ensure_ascii=False).encode() if body is not None else None
    req=urllib.request.Request(url+path,data=data,headers={'Content-Type':'application/json'} if data is not None else {})
    with urllib.request.urlopen(req,timeout=180 if data else 10) as r:return json.load(r)
assert call('/health/ready')['ready'],'Core not READY'
cases=[('Chọn 1 đáp án','single_choice','Khung gồm 16 byte dữ liệu và 4 byte phụ trợ được truyền với tốc độ 1 Mbit/s. Tính thời gian phát cả khung?',{'A':'160 μs','B':'320 μs','C':'16 μs','D':'140 μs'},'A'),('Chọn nhiều đáp án','multi_answer','Chọn các số nguyên dương?',{'A':'1','B':'-2','C':'3','D':'-4'},'AC'),('Đúng/sai','true_false','Một byte có 8 bit.',{'A':'Đúng','B':'Sai'},'TRUE')]
def answer(d,kind):
    x=str(d.get('canonical_answer',d.get('answer'))).strip().upper()
    if kind=='true_false':return 'TRUE' if x in ('TRUE','Đ','ĐÚNG','A') else 'FALSE' if x in ('FALSE','S','SAI','B') else x
    return ''.join(sorted(x.replace(',','').replace(' ','')))
fail=[]
for tag,kind,stem,opts,gold in cases:
    suffix='\n'.join(k+'. '+v for k,v in opts.items());records=[]
    official={'single_choice':'Câu hỏi: '+stem+'\nĐáp án:\n'+suffix,'multi_answer':'1. MCQ\nCâu hỏi (có nhiều đáp án đúng): '+stem+'\nĐáp án:\n'+suffix,'true_false':'2. T/F\nCâu hỏi (đúng hay sai?): '+stem}[kind]
    variant={'single_choice':'**Câu hỏi [CHỈ CHỌN MỘT ĐÁP ÁN]:** '+stem+'\nĐáp án:\n'+suffix,'multi_answer':'Câu hỏi (Nhiều câu trả lời đúng): '+stem+'\nĐáp án:\n'+suffix,'true_false':'Câu hỏi [Xác định mệnh đề đúng hay sai]: '+stem}[kind]
    if call('/api/parse',{'raw':variant})!={'question_type':kind,'question':stem,'options':opts}:fail.append(kind+' variant parse')
    for name,raw in [('old',f'Câu 1. ({tag})\n{stem}\n{suffix}'),('BTC',('' if kind=='single_choice' else '['+tag+'] ')+'Câu hỏi: '+stem+'\nĐáp án:\n'+suffix),('official',official)]:
        t=time.perf_counter();q=call('/api/parse',{'raw':raw});r=call('/api/text',{'raw':raw});elapsed=time.perf_counter()-t
        ok=q=={'question_type':kind,'question':stem,'options':opts} and r.get('parsed')==q and r.get('valid') is True and answer(r,kind)==gold
        records.append(r);print(kind,name,answer(r,kind),r.get('route'),r.get('method'),r.get('solver_rule'),f'{elapsed:.3f}s','PASS' if ok else 'FAIL',flush=True)
        if not ok:fail.append(kind+' '+name)
    if kind=='single_choice' and any(r.get('method')!='calculation' for r in records):fail.append('CALC Fast Path not preserved')
for q in ['Câu hỏi: Q?\nĐáp án:\nA. X\nC. Y','Câu hỏi: [Chọn 2 đáp án] Q?\nĐáp án:\nA. X\nB. Y\nC. Z\nD. W']:
    try:call('/api/text',{'raw':q});fail.append('malformed accepted')
    except urllib.error.HTTPError as e:
        if e.code!=422:fail.append('malformed wrong HTTP '+str(e.code))
if fail:raise SystemExit('BTC SMOKE FAIL: '+str(fail))
print('BTC LIVE SMOKE PASS (9 inference requests; not full benchmark)')
