"""Keep v215 count implementation; report exact failing component instead of swallowing trace."""
import json,traceback,sys,argparse,gzip,hashlib,math
from pathlib import Path
import parameter_audit as old

def tii_budget(runtime):
 return old.tii_budget(runtime)

def audit(models,adapter,runtime):
 report={'checkpoint_budget_pass':False,'limit':old.LIMIT,'components':{},'errors':[],'server_ocr_included':False,'scope':'Server only; account separately for client OCR if contest rules include it'}
 for name,path,is_adapter in [('generator_including_vision',Path(models)/'generator',False),('embedding',Path(models)/'encoder',False),('lora',adapter,True)]:
  try:report['components'][name]=old.checkpoint(path,is_adapter)
  except Exception as e:report['errors'].append({'component':name,'error':str(e)})
 try:report['tii']=tii_budget(runtime)
 except Exception as e:report['errors'].append({'component':'tii','error':str(e)})
 try:
  budget=Path(models)/'budget_tokenizer'
  if not budget.is_dir() or any(p.is_file() and p.suffix in ('.safetensors','.bin','.pt','.pth','.onnx','.gguf') for p in budget.rglob('*')):raise ValueError('Missing or non-tokenizer snapshot')
 except Exception as e:report['errors'].append({'component':'budget_tokenizer','error':str(e)})
 if not report['errors']:
  total=sum(r['stored_elements'] for r in report['components'].values())+report['tii']['reserved_elements']
  report.update(budgeted_elements=total,remaining=old.LIMIT-total,checkpoint_budget_pass=0<total<=old.LIMIT)
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument('--'+x,type=Path,required=True) for x in ('models','adapter','runtime','out')];a=p.parse_args();r=audit(a.models,a.adapter,a.runtime);a.out.write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));sys.exit(0 if r['checkpoint_budget_pass'] else 1)
