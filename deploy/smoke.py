"""Client-only production smoke and optional external JSONL regression suite.
Python 3 standard library. No benchmark data is staged in Docker.
"""
import argparse,json,time,urllib.request,urllib.error,re,sys,statistics
from pathlib import Path

def canonical(value,kind):
    if kind=='true_false':
        if isinstance(value,bool):return value
        if not isinstance(value,str):return None
        v=value.strip().casefold().rstrip('.')
        if v in ('true','đúng','đ','a'):return True
        if v in ('false','sai','s','b'):return False
        return None
    if isinstance(value,list):value=','.join(map(str,value))
    if not isinstance(value,str) or not re.fullmatch(r'[A-F](?:[\s,;/]+[A-F])*',value.strip().upper()):return None
    labels=re.findall('[A-F]',value.upper())
    if len(set(labels))!=len(labels) or (kind=='single_choice' and len(labels)!=1) or (kind=='multi_answer' and len(labels)<2):return None
    return ''.join(sorted(labels))

def main():
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:9010');p.add_argument('--timeout',type=int,default=900);p.add_argument('--request-timeout',type=int,default=120);p.add_argument('--cases',type=Path);p.add_argument('--out',type=Path,default=Path('docker_test_results.json'));a=p.parse_args();base=a.url.rstrip('/')
    def get(path,body=None,timeout=10):
        r=urllib.request.Request(base+path,data=None if body is None else json.dumps(body,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'} if body is not None else {})
        with urllib.request.urlopen(r,timeout=timeout) as f:return f.read()
    end=time.monotonic()+a.timeout
    while True:
        try:
            h=json.loads(get('/health/ready'))
            if h['ready'] and h['profile']=='v215_balanced' and h['budget']['checkpoint_budget_pass']:break
            raise ValueError(str(h))
        except (OSError,ValueError,KeyError) as e:
            if time.monotonic()>=end:raise SystemExit(f'READY failed: {e}')
            time.sleep(3)
    print('READY + parameter budget PASS',flush=True)
    assets=['/','/app.js','/style.css','/math_rules.json','/vendor/codemirror.js','/assets/tesseract.min.js','/assets/worker.min.js','/assets/lang/vie.traineddata.gz','/assets/lang/eng.traineddata.gz','/assets/core/tesseract-core-lstm.wasm.js','/assets/core/tesseract-core-lstm.wasm','/assets/core/tesseract-core-simd-lstm.wasm.js','/assets/core/tesseract-core-simd-lstm.wasm']
    problems=[]
    for path in assets:
        try:
            if not get(path,timeout=60):raise ValueError('empty asset')
        except Exception as e:problems.append(f'{path}: {e}')
    print(f'Static assets: {len(assets)-len(problems)}/{len(assets)}',flush=True)
    cases=[{'id':'smoke-sc','kind':'single_choice','raw':'Câu 1. (Chọn 1 đáp án)\nSố nào là số nguyên dương?\n\nA. -2\nB. 0\nC. 3\nD. -1','answer':'C'},
           {'id':'smoke-ma','kind':'multi_answer','raw':'Câu 2. (Chọn nhiều đáp án)\nChọn các số dương?\n\nA. 1\nB. -2\nC. 3\nD. -4','answer':['A','C']},
           {'id':'smoke-tf','kind':'true_false','raw':'Câu 3. (Đúng/sai)\nMột byte có 8 bit.\n\nA. Đúng\nB. Sai','answer':True},
           {'id':'smoke-tf-false','kind':'true_false','raw':'Câu 4. (Đúng/sai)\nMột byte có 3 bit.\n\nA. Đúng\nB. Sai','answer':False}]
    for path,body,status in [('/api/image',{},404),('/api/review',{},404),('/api/text',{'raw':'x','image':'abc'},422),('/api/text',{'raw':'Câu 1. (Chọn 1 đáp án)\nQ?\nA. X\nC. Y'},422)]:
        try:get(path,body);problems.append(f'{path}: should reject {status}')
        except urllib.error.HTTPError as e:
            if e.code!=status:problems.append(f'{path}: HTTP {e.code}, expected {status}')
        except Exception as e:problems.append(str(e))
    if a.cases:cases.extend(json.loads(l) for l in a.cases.read_text(encoding='utf-8-sig').splitlines() if l.strip())
    rows=[]
    for c in cases:
        t=time.perf_counter();row={'id':c['id'],'kind':c['kind'],'expected':c['answer']}
        try:
            r=json.loads(get('/api/text',{'raw':c['raw']},a.request_timeout))
            v=canonical(r.get('canonical_answer'),c['kind']);g=canonical(c['answer'],c['kind']);display=canonical(r.get('answer'),c['kind'])
            row.update(response=r,valid=r.get('valid') is True and v is not None and display==v,prediction=v,correct=r.get('valid') is True and v is not None and v==g and display==v)
        except Exception as e:row.update(valid=False,correct=False,error=str(e))
        row['http_seconds']=time.perf_counter()-t;rows.append(row)
        print(f"{c['id']}: {'OK' if row['correct'] else 'FAIL'} {row['http_seconds']:.2f}s canonical={row.get('prediction')} expected={row['expected']}",flush=True)
        a.out.write_text(json.dumps({'problems':problems,'results':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    try:
        if not json.loads(get('/health/ready'))['ready']:problems.append('not READY after requests')
    except Exception as e:problems.append(f'health after requests: {e}')
    groups={}
    for name,rs in [('smoke',rows[:4]),('external',rows[4:])]:
        if rs:groups[name]={'n':len(rs),'correct':sum(x['correct'] for x in rs),'valid':sum(x['valid'] for x in rs),'mean_http_seconds':statistics.mean(x['http_seconds'] for x in rs)}
    a.out.write_text(json.dumps({'health':h,'problems':problems,'summary':groups,'results':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(groups,ensure_ascii=False));print('Problems:',problems);print('Report:',a.out)
    print('PASS' if not problems and all(x['correct'] for x in rows) else 'FAIL')
    return int(bool(problems) or not all(x['correct'] for x in rows))
if __name__=='__main__':sys.exit(main())
