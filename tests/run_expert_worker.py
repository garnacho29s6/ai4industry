"""One process per expert, after baseline server exits. No gold in worker input."""
import argparse,json,os,time,traceback
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--key',required=True,choices=['mdeberta','semviqa','vimrc']);p.add_argument('--input',type=Path,required=True);p.add_argument('--budget',type=Path,required=True);p.add_argument('--path',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--wheel',type=Path);p.add_argument('--backbone',type=Path);p.add_argument('--hints',type=Path);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=True)
 from fullbook.compiler.neural_verifier import Verifier,experiment
 from fullbook.compiler.all_experts import SemVerifier,Reader
 from fullbook.compiler.expert_evidence import reader_hints
 from sample_parser import install
 import torch
 # Native validator needs the same parser contract, without starting Qwen.
 install()
 assert torch.cuda.is_available(),'CUDA unavailable in expert worker'
 torch.cuda.reset_peak_memory_stats();t=time.perf_counter();budget=json.loads(a.budget.read_text())
 if a.key=='mdeberta':model=Verifier(a.path,budget)
 elif a.key=='semviqa':model=SemVerifier(a.path,budget,a.wheel,a.backbone)
 else:model=Reader(a.path,budget)
 assert model.device=='cuda','expert CPU fallback cannot be compared to GPU latency'
 audit={**model.audit,'load_ms':round((time.perf_counter()-t)*1000,3)}
 (a.out/'audit.json').write_text(json.dumps(audit,indent=2));os.environ['AI4I_V226_NLI']='shadow'
 # Warmup is synthetic, independent of QA cases; only latency after warmup is reported.
 if a.key=='vimrc':model.score('Một byte gồm bao nhiêu bit?',['Một byte gồm tám bit.'])
 else:model.score([('Một byte gồm tám bit.','Một byte gồm tám bit.')])
 hints={}
 if a.hints and a.hints.is_file():
  hints={x['id']: (x.get('report') or {}).get('hints',{}) for x in map(json.loads,a.hints.read_text().splitlines())}
 with (a.out/'rows.jsonl').open('w') as f:
  for line in a.input.read_text().splitlines():
   x=json.loads(line);ctx=x['context'];r=None
   if ctx:
    if a.key=='vimrc':
     r=reader_hints(x['raw'],ctx,model)
     from fullbook.compiler.reader_proof import audit as reader_audit
     r['numeric_audit']=reader_audit(x['raw'],ctx,r['hints'])
     from fullbook.compiler.semantic_claim import audit as semantic_audit
     r['semantic_without_reader']=semantic_audit(x['raw'],ctx['binding'])
     r['semantic_fusion']=semantic_audit(x['raw'],ctx['binding'],r['hints'])
     r['semantic_fusion']['strict_reader_candidate']=r['semantic_fusion']['candidate'] if r['semantic_fusion']['reader_complete'] else None
    else:
     ctx['expert_retrieval']='section_v2';r=experiment(x['raw'],x['baseline'],ctx,model)
     if hints.get(x['id']):
      fused=experiment(x['raw'],x['baseline'],{**ctx,'reader_hints':hints[x['id']]},model)
      if fused is not None and r is not None:r['reader_fusion']=fused
   f.write(json.dumps({'id':x['id'],'report':r},ensure_ascii=False)+'\n');f.flush()
   print('expert',a.key,x['id'],r.get('candidate') if r else None,flush=True)
 audit.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved());(a.out/'audit.json').write_text(json.dumps(audit,indent=2))
if __name__=='__main__':
 try:main()
 except Exception:traceback.print_exc();raise
