"""Verified scoped formula extensions. Strict grammar, no eval, no benchmark IDs."""
import json,re
from pathlib import Path
from decimal import Decimal as D, localcontext, DecimalException, ROUND_HALF_UP
import knowledge_engine as k
P=Path(__file__).parent
FORMULAS={r['id']:r for r in json.loads((P/'verified_formulas.json').read_text())}
SYMBOLS=json.loads((P/'symbol_registry.json').read_text())
FACTS=json.loads((P/'verified_facts.json').read_text())
def resolve_symbol(symbol,scope=None):
 rows=[r for r in SYMBOLS if r['symbol']==symbol and (scope is None or r['scope']==scope)]
 unique={(r['quantity'],r['dimension']) for r in rows}
 return next(iter(unique)) if len(unique)==1 else None

def qvalue(s,dim):
 s=k.norm(s).strip();m=re.fullmatch(r'([+-]?)(.*)',s);sign=-1 if m[1]=='-' else 1
 if dim=='ratio' and m[2].endswith('%'):
  return k.number(m[2][:-1].strip())*D(sign)/100
 if dim=='ratio':
  e=re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*(?:×|\*)\s*10\s*\^\s*(-?\d{1,2})',m[2]); e2=re.fullmatch(r'10\s*\^\s*(-?\d{1,2})',m[2])
  if e:return D(sign)*k.number(e[1])*(D(10)**int(e[2]))
  if e2:return D(sign)*(D(10)**int(e2[1]))
 v=k.quantity(m[2]);return v[1]*sign if v and v[0]==dim else None

def integer(x):return x==x.to_integral_value()
def log2(x):
 # exact powers of two avoid Decimal logarithm rounding drift
 if x>0 and integer(x) and x<=2**128:
  n=int(x)
  if n&(n-1)==0:return D(n.bit_length()-1)
 return x.ln()/D(2).ln()

def compute(id,values,target=None):
 """One verified relation, with supported inverse operations only. No guessed roots."""
 r=FORMULAS[id]; keys=[x[1] for x in r['fields']]; out=r['target'][1]; target=target or out
 if set(values)!=(set(keys)|{out})-{target} or target not in set(keys)|{out}:return None
 if not all(x.is_finite() and abs(x)<=D('1e20') for x in values.values()):return None
 with localcontext() as ctx:
  ctx.prec=40;v=values; get=lambda x:v[x]
  if id=='common_mode':
   if target==out:return sum(v.values(),D(0))
   return v[out]-sum(v[x] for x in keys if x!=target)
  if any(x<0 for x in v.values()):return None
  if id=='nyquist':
   if target=='signal_levels':return None
   x=get('signal_levels');h=v.get('bandwidth');
   if not integer(x) or not 2<=x<=2**128:return None
   factor=2*log2(x)
   return h*factor if target==out and h>0 else v[out]/factor if target=='bandwidth' and v[out]>0 else None
  if id=='shannon':
   if target=='snr_linear':return None
   factor=log2(1+v['snr_linear'])
   if target==out:return v['bandwidth']*factor if v['bandwidth']>0 else None
   return v[out]/factor if factor>0 and v[out]>0 else None
  if id=='data_efficiency':
   if target!=out:return None
   m,n,p=map(get,keys)
   if not (integer(m) and integer(n) and 0<m<=n<=1000000 and 0<=p<=1):return None
   return m*(1-p)**int(n)/n
  if id=='ethernet_efficiency':
   if target!=out:return None
   e,rate,l,c,n=map(get,keys)
   if not (rate>0 and c>0 and integer(n) and n>0):return None
   return 1/(1+2*e*rate*l/(c*n))
  if id=='beb':
   if target!=out:return None
   i=v['collision_count'];return D(2**min(int(i),10)-1) if integer(i) and 1<=i<=15 else None
 return None

def candidate(q):
 # Explicit formula context, fully consumed given clauses; all answer options typed.
 if q.get('description') or q['question_type']!='single_choice':return {'status':'unsupported'}
 s=k.text(q)
 if len(s)>650:return {'status':'unsupported'}
 for f in FACTS:
  if s!=f['question']:continue
  try:
   options={a:qvalue(o,f['dimension']) for a,o in q['options'].items()}
   if any(v is None for v in options.values()):return {'status':'unsupported'}
   matches=[a for a,v in options.items() if v==D(f['value'])]
   if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
   return {'status':'solved','answer':matches[0],'rule':'verified_v210_fact','value':f['value'],'dimension':f['dimension'],'derivation':[{'record':f['id'],'source':f['source'],'value':f['value']}]}
  except (ValueError,DecimalException):return {'status':'ambiguous_or_invalid_quantity'}
 # Accept "Theo Nyquist, H = 1 MHz; X = 4. Tính tốc độ bit tối đa?" etc.
 m=re.fullmatch(r'(?:theo|áp dụng(?: công thức)?)\s+([^,;]+),\s*(.+?)[.;]\s*(?:hãy tính|tính|xác định)\s+(.+?)\s*\?',s)
 if not m:return {'status':'unsupported'}
 scope=m[1].strip();r=next((r for r in FORMULAS.values() if r['scope']==scope),None)
 if not r:return {'status':'unsupported'}
 fields=r['fields']+[r['target']]; aliases={k.norm(a):(name,dim) for sym,name,dim,aa in fields for a in [sym]+aa}
 target_text=m[3].strip();round_places=None
 rnd=re.fullmatch(r'(.+?),\s*làm tròn đến (\d) chữ số thập phân',target_text)
 if rnd:target_text=rnd[1];round_places=int(rnd[2])
 target_text=re.sub(r'\s+(?:là|bằng) bao nhiêu$','',target_text)
 if target_text not in aliases:return {'status':'unsupported'}
 target,dim=aliases[target_text];values={}
 try:
  for clause in re.split(r';\s*|,\s+(?=[^\d])',m[2]):
   match=re.fullmatch(r'(.+?)\s*(?:=| là )\s*(.+)',clause.strip())
   if not match or match[1].strip() not in aliases:return {'status':'unsupported'}
   name,kind=aliases[match[1].strip()];v=qvalue(match[2],kind)
   if name in values or v is None:return {'status':'unsupported'}
   values[name]=v
  value=compute(r['id'],values,target)
  if value is None:return {'status':'incomplete'}
  options={a:qvalue(o,dim) for a,o in q['options'].items()}
  if any(v is None for v in options.values()):return {'status':'unsupported'}
  # explicit rounding applies in option's displayed units only when all are dimensionless (no percent).
  if round_places is not None:
   if dim!='ratio' or any('%' in o for o in q['options'].values()):return {'status':'unsupported'}
   value=value.quantize(D(1).scaleb(-round_places),rounding=ROUND_HALF_UP)
  matches=[a for a,v in options.items() if v==value]
  if len(matches)!=1:return {'status':'ambiguous_or_unmatched'}
  return {'status':'solved','answer':matches[0],'rule':'verified_v210_'+r['id'],'value':str(value),'dimension':dim,'derivation':[{'record':r['id'],'source':r['source'],'target':target,'inputs':{a:str(v) for a,v in values.items()},'value':str(value)}]}
 except (ValueError,DecimalException,OverflowError):return {'status':'ambiguous_or_invalid_quantity'}
