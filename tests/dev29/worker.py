"""Gold-blind worker. Evaluation labels are joined in the host runner only."""
import argparse,json,time
from pathlib import Path
from linker import evaluate,lexical

def main():
 p=argparse.ArgumentParser();p.add_argument('--key',choices=['lexical','bge','e5'],required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--model',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 from fullbook.bridge import verify_bank,runtime_binding,binding_summary
 from fullbook.compiler.universal_reasoner import Engine
 from ai4industry.runtime import ROOT
 from release_v215 import check_runtime,check_overlay
 from audit_budget import audit
 from fullbook.compiler.all_experts import audit_snapshot
 import torch
 # All workers check real runtime source binding and account for retained Vi-MRC.
 # Check_runtime is done once by runner prior to workers; no Qwen model is loaded.
 check_overlay();verify_bank();binding=runtime_binding(str(ROOT));engine=Engine()
 budget=audit(ROOT/'models',Path('/app/epoch_2'),ROOT)
 if not budget['checkpoint_budget_pass']:raise ValueError('baseline budget')
 reader=audit_snapshot('/app/experimental_models/vimrc','vimrc',budget)
 if not torch.cuda.is_available():raise RuntimeError('GPU unavailable')
 report={'budget':budget,'retained_reader':reader,'binding':binding_summary(binding),'key':a.key,'runtime_only':True}
 if a.key=='lexical':score=lexical
 else:
  from models import Encoder
  torch.cuda.reset_peak_memory_stats();m=Encoder(a.model,a.key,budget,reader['checkpoint_elements']);report['encoder']=m.audit;score=m.score
  # Warmup excludes all evaluation phrases. One worker / checkpoint at a time.
  score('tốc độ truyền',['tốc độ truyền dữ liệu','địa chỉ trạm'])
  torch.cuda.synchronize()
 (a.out/'audit.json').write_text(json.dumps(report,indent=2))
 rows=[json.loads(x) for x in a.input.read_text().splitlines() if x.strip()]
 if any(set(r)!= {'id','raw'} for r in rows) or len({r['id'] for r in rows})!=len(rows):raise ValueError('worker input contract')
 with (a.out/'rows.jsonl').open('w') as f:
  for r in rows:
   result=evaluate(r['raw'],binding,engine,score,a.key)
   f.write(json.dumps({'id':r['id'],'report':result},ensure_ascii=False)+'\n');f.flush();print('DEV29',a.key,r['id'],result['candidate'],result['selection'],result.get('reason'),result.get('error'),flush=True)
 if a.key!='lexical':report['peak_allocated_bytes']=torch.cuda.max_memory_allocated();report['peak_reserved_bytes']=torch.cuda.max_memory_reserved()
 (a.out/'audit.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
