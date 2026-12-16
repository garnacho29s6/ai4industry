"""Persistent, offline core competition terminal. A single engine per process."""
from sample_parser import checked_predict
import argparse,sys,json,time,inspect,os,hashlib
from pathlib import Path
from contextlib import redirect_stdout,redirect_stderr

def resource_ids(ai):
    return tuple(id(getattr(ai,n)) for n in ('model','encoder','indexes','emb','builder','processor'))

def rss_bytes():
    try:
        for line in Path('/proc/self/status').read_text().splitlines():
            if line.startswith('VmRSS:'):return int(line.split()[1])*1024
    except OSError:pass
    return None

def display(r):
    if not r.get('valid') or r.get('answer') is None:return 'INVALID — kiểm tra đề hoặc định dạng'
    return f"ĐÁP ÁN: {r['answer']}"

def session(ai,*,read=input,write=print,guard_kwargs=None,log=None,debug=None,output_style='human'):
    guard_kwargs=guard_kwargs or {};initial=resource_ids(ai);n=0
    while True:
        try:raw=read('❯ ')
        except (EOFError,KeyboardInterrupt):break
        if raw.strip().lower() in ('/exit','/quit'):break
        if raw.strip().lower()=='/status':
            write('READY | giữ nguyên engine | '+str(n)+' câu',flush=True);continue
        if not raw.strip():continue
        started=time.perf_counter()
        try:
            with redirect_stdout(debug or sys.stderr),redirect_stderr(debug or sys.stderr):r=checked_predict(ai,raw,output_style=output_style,**guard_kwargs)
        except Exception as exc:
            # Fatal errors should not silently leave a stale answer onscreen.
            write(f'ERROR — {exc}',flush=True)
            if 'cuda' in str(exc).lower() or 'out of memory' in str(exc).lower():raise
            continue
        if resource_ids(ai)!=initial:raise RuntimeError('Persistent resource identity changed; stop competition session')
        elapsed=time.perf_counter()-started;n+=1
        write(display(r),flush=True)
        write(f"{elapsed:.3f}s | {r.get('method','?')} | {r.get('route','?')}",flush=True)
        if log is not None:
            entry={'number':n,'seconds':elapsed,'valid':bool(r.get('valid')),'answer':r.get('canonical_answer',r.get('answer')),'method':r.get('method'),'route':r.get('route'),'resource_identity_unchanged':True}
            log.write(json.dumps(entry,ensure_ascii=False)+'\n');log.flush()
    return n

def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',default='v215_accuracy',choices=['v215_accuracy','v215_balanced','v215_speed','v215_race','v215_tail']);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--models-dir',type=Path);p.add_argument('--indexes-dir',type=Path);p.add_argument('--output-style',default='human',choices=['human','letters','canonical']);p.add_argument('--log',type=Path);p.add_argument('--audit-out',type=Path,required=True);p.add_argument('--smoke-only',action='store_true');a=p.parse_args()
    from ai4industry.runtime import ROOT,offline_env,model_path,config_at,read_json
    offline_env()
    from ai4industry.competition import render_raw
    from ai4industry import AI4Industry
    import v215_overlay
    from parameter_audit import audit
    from quick_v215 import probe
    from release_v215 import check_runtime,check_overlay
    check_runtime(ROOT,a.adapter);check_overlay()
    # Exact live-parser acceptance, no newly written parser replacing FTReady.
    checks=probe()
    if not all(x['passed'] for x in checks if x['required']):raise RuntimeError('Quick Mode contract failed: '+json.dumps([x for x in checks if not x['passed']],ensure_ascii=False))
    models=a.models_dir or ROOT/'models';config=config_at(ROOT)
    # Engine performs full snapshot integrity verification during startup.
    parameter_report=audit(models,a.adapter,ROOT)
    if not parameter_report['checkpoint_budget_pass']:raise RuntimeError('7B parameter budget not verified')
    a.audit_out.parent.mkdir(parents=True,exist_ok=True)
    a.audit_out.write_text(json.dumps({'parameter':parameter_report,'quick':checks,'ready':False},ensure_ascii=False,indent=2))
    v215_overlay.install(a.mode)
    from sample_parser import probe_guard,regression_prompts
    probe_guard()
    print('Khởi tạo tài nguyên một lần...',flush=True)
    with redirect_stdout(sys.stderr):
        ai=AI4Industry(adapter=a.adapter,models_dir=models,indexes_dir=a.indexes_dir,precision='nf4-fp16',vision_resolution='fixed512')
        if 'tii_mode' not in inspect.signature(ai.predict_raw_with_trace).parameters:raise RuntimeError('Actual FTReady guard required; handoff runtime is not a competition release')
        guard={'tii_mode':'guard'}
        # Synthetic warm-up, no benchmark labels, no future questions. Text, TF, MA, CALC.
        examples=[render_raw(read_json(ROOT/'example_question.json'),inline=True),
            'tf Mô hình OSI có 7 lớp? a, Đúng b, Sai',
            'ma Chọn hai giao thức tầng giao vận? a, TCP b, UDP c, ARP d, Ethernet',
            'sc Mã FT2 có 9 byte dữ liệu. Tổng số bit là bao nhiêu? a, 72 bit b, 80 bit c, 88 bit d, 96 bit']
        examples.extend(regression_prompts())
        ids=resource_ids(ai);warm=[]
        for raw in examples:
            t=time.perf_counter();r=checked_predict(ai,raw,output_style='canonical',**guard)
            if not r.get('valid') or resource_ids(ai)!=ids:raise RuntimeError('Warm-up invalid or resources replaced')
            warm.append({'seconds':time.perf_counter()-t,'route':r.get('route'),'method':r.get('method')})
    ai.torch.cuda.synchronize()
    mem={'ram_rss_bytes':rss_bytes(),'vram_allocated_bytes':ai.torch.cuda.memory_allocated(),'vram_reserved_bytes':ai.torch.cuda.memory_reserved()}
    a.audit_out.write_text(json.dumps({'parameter':parameter_report,'quick':checks,'warmup':warm,'memory_after_warmup':mem,'ready':True,'gpu':ai.gpu,'profile':a.mode},ensure_ascii=False,indent=2))
    print(f'READY | {ai.gpu} | {a.mode} | {parameter_report["budgeted_elements"]:,} / 7B (checkpoint audit)',flush=True)
    print('Nhập Quick Mode hoặc đề đầy đủ. /status · /exit',flush=True)
    if a.smoke_only:return
    if a.log:
        a.log.parent.mkdir(parents=True,exist_ok=True)
        with a.log.open('a',encoding='utf8') as f,a.log.with_suffix('.debug.log').open('a',encoding='utf8') as dbg:session(ai,guard_kwargs=guard,log=f,debug=dbg,output_style=a.output_style)
    else:session(ai,guard_kwargs=guard,output_style=a.output_style)
if __name__=='__main__':main()
