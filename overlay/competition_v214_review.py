"""Persistent interactive runtime. Same FTReady raw parser; one engine per process."""
import argparse,sys,json,time,inspect
from pathlib import Path
from contextlib import redirect_stdout

def session(ai,read=input,write=print,output_style='human',guard_kwargs=None):
 guard_kwargs=guard_kwargs or {}
 while True:
  try:raw=read('> ')
  except (EOFError,KeyboardInterrupt):break
  if raw.strip() in ('/exit','/quit'):break
  if not raw.strip():continue
  try:
   with redirect_stdout(sys.stderr):r=ai.predict_raw_with_trace(raw,output_style=output_style,**guard_kwargs)
   if r['valid']:write(f"{r['answer']}  [{r['seconds']:.3f}s]",flush=True)
   else:write('INVALID — kiểm tra lại đề hoặc phương án',flush=True)
  except Exception as e:write(f'INPUT ERROR — {e}',flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',default='v214_review_knowledge');p.add_argument('--adapter',type=Path,required=True);p.add_argument('--models-dir',type=Path);p.add_argument('--indexes-dir',type=Path);p.add_argument('--precision',default='nf4-fp16',choices=['nf4-fp16','nf4-bf16','fp16','bf16']);p.add_argument('--output-style',default='human',choices=['human','letters','canonical']);a=p.parse_args()
 import v214_review_overlay
 v214_review_overlay.install(a.mode)
 from ai4industry import AI4Industry
 from ai4industry.runtime import ROOT
 from ai4industry.competition import render_raw
 from ai4industry.runtime import read_json
 print('Loading resources once...',flush=True)
 with redirect_stdout(sys.stderr):
  ai=AI4Industry(adapter=a.adapter,models_dir=a.models_dir,indexes_dir=a.indexes_dir,precision=a.precision,vision_resolution='fixed512')
  sig=inspect.signature(ai.predict_raw_with_trace)
  guard={'tii_mode':'guard'} if 'tii_mode' in sig.parameters else {}
  if not guard:print('Notice: runtime raw method has no explicit tii_mode; using its own parser defaults.',file=sys.stderr)
  warm=ai.predict_raw_with_trace(render_raw(read_json(ROOT/'example_question.json'),inline=True),**guard)
  if not warm['valid']:raise RuntimeError('Warmup invalid; do not enter competition mode')
 print(f'READY | {ai.gpu} | {a.mode} | /exit to quit',flush=True)
 session(ai,output_style=a.output_style,guard_kwargs=guard)
if __name__=='__main__':main()
