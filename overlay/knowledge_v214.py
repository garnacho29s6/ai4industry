'''Conservative source-grounded scalar/relation lookup. All resources loaded once at import.'''
import json,re,unicodedata
from pathlib import Path
from fractions import Fraction as F
from decimal import DecimalException
import calc_v211 as graph
from ai4industry.competition import strip_type_tag,binary_options
from ai4industry import policy
ROOT=Path(__file__).parent
RECORDS=json.loads((ROOT/'facts_v214.json').read_text())
def norm(s):
 return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s).casefold().replace('µ','μ').replace('–','-').replace('−','-')).strip().rstrip(' .?')
def clean_stem(s):
 s=strip_type_tag(s)
 # Common type headers are metadata, not part of the question semantics.
 return re.sub(r'^\s*\(\s*chọn\s+(?:1|một)\s+đáp án\s*\)\s*','',s,flags=re.I).strip()
def esc(s):return re.escape(norm(s))
# Case-folding unit strings would confuse B/s with b/s: use original option string for numeric parsing.
UNITS={'lớp':{'lớp':1,'tầng':1},'trạm':{'trạm':1,'trạm tớ':1},'thiết bị':{'thiết bị':1},'khe':{'khe':1,'khe thời gian':1},'thời gian bit':{'thời gian bit':1,'chu kỳ bit':1},'bit':{'bit':1,'bits':1,'byte':8,'bytes':8},'byte':{'byte':1,'bytes':1,'bit':F(1,8),'bits':F(1,8)},'m':{'m':1,'km':1000,'mét':1,'met':1},'bit/s':{'bit/s':1,'bps':1,'kbit/s':1000,'kbps':1000,'mbit/s':1000000,'mbps':1000000},'Ω':{'ω':1,'ohm':1,'kω':1000,'kohm':1000}}
COUNT={'lớp','trạm','thiết bị','khe','thời gian bit','bit','byte'}
def number(s,unit):
 m=re.fullmatch(r'\s*(\d{1,9}(?:[.,]\d{1,6})?)\s*(.*?)\s*',s)
 if not m:raise ValueError('not a scalar')
 raw=m[2];u=norm(raw);v=F(m[1].replace(',','.'))
 if not u and unit in COUNT:return v
 if unit=='bit/s' and re.search(r'B(?:/s|ps)$',raw):raise ValueError('byte rate')
 if u not in UNITS[unit]:raise ValueError('unknown unit')
 return v*UNITS[unit][u]
# Two directions of exact relation grammar. Only known, complete scopes, no token similarity.
PREFIX=r'(?:(?:theo (?:giáo trình|mô hình osi)|trong giáo trình),? )?'
PATTERNS=[]
for r in RECORDS:
 for s in r['subject']:
  for rel in r['relation']:
   for p in [esc(s)+' '+esc(rel),esc(rel)+' (?:của|trong) '+esc(s)]:
    PATTERNS.append((re.compile(PREFIX+p),r))
# Exact phrase-based positive propositions for closed scoped numeric attributes. No generic negation inference.
# Compositional surface forms for specific closed attributes, derived from source terminology.
# The entire statement must match, rather than just containing topic keywords.
EXTRA={
 'osi.count':[r'(?:trong|theo) mô hình (?:quy chiếu |qui chiếu |tham chiếu )?(?:iso/)?osi,? (?:chức năng(?: hay dịch vụ)?|dịch vụ)(?: của (?:một )?hệ thống truyền thông)? (?:được chia|được phân|chia|phân) thành bao nhiêu lớp',r'mô hình (?:quy chiếu |qui chiếu |tham chiếu )?(?:iso/)?osi (?:có|gồm|được chia thành) bao nhiêu (?:lớp|tầng)'],
}
for side,words,num in [('1d','(?:một|1)','1d'),('2d','(?:hai|2)','2d')]:
 parity=rf'(?:phương pháp (?:kiểm tra bằng )?)?(?:bit chẵn lẻ|parity(?: bit)?|mã parity) {words} chiều(?: \((?:{num} parity bit|parity {words} chiều)\))?'
 EXTRA['parity.'+side+'.hd']=[rf'khoảng cách hamming(?: \(hd\))? của {parity} (?:luôn )?(?:là|bằng) bao nhiêu',rf'{parity} (?:có )?khoảng cách hamming(?: \(hd\))? (?:là|bằng) bao nhiêu']
for r in RECORDS:
 for p in EXTRA.get(r['id'],[]):PATTERNS.append((re.compile(PREFIX+p),r))
PROPOSITIONS=[]
for r in RECORDS:
 if r['kind']=='number':
  for s in r['subject']:
   if r['id']=='osi.count':p=esc(s)+r' (?:có|gồm|được chia thành) (.+)'
   elif r['id'].startswith('parity.'):p=esc(s)+r' có khoảng cách hamming (?:là|bằng) (.+)'
   else:continue
   PROPOSITIONS.append((re.compile(PREFIX+p),r))
DANGEROUS=re.compile(r'\b(?:ngoại trừ|ngoại lệ|không đúng|không phải|tất cả|cả hai|các phương án|các đáp án|a và b|b và c|a hoặc b)\b',re.I)
def answer(q,letter,rule,source,**extra):
 return dict(status='solved',answer=letter,rule=rule,derivation=[{'source':source}],**extra)
def candidate(q):
 if q.get('description') or policy.needs_vision(q) or len(q['question'])>550:return {'status':'unsupported'}
 s=norm(clean_stem(q['question']));opts=q['options'];kind=q['question_type']
 if kind=='true_false' and binary_options(opts):
  found=[]
  for p,r in PROPOSITIONS:
   m=p.fullmatch(s)
   if m:
    try:found.append((number(m[1],r['unit'])==F(r['value']),r))
    except (ValueError,ZeroDivisionError):return {'status':'unsupported_quantity'}
  if len({r['id'] for _,r in found})==1:
   truth,r=found[0];return answer(q,'True' if truth else 'False','verified_v214_fact',r['source'],record=r['id'],value=r['value'])
  # Explicit scoped example of signal dominance, not a global voltage law.
  m=re.fullmatch(r'(?:trong|theo) ví dụ (?:mã hóa bit |mã hóa )?(?:của )?csma/ca(?: trong giáo trình)?,? mức điện áp (cao|thấp) (?:có thể |sẽ )?lấn át mức (?:điện áp )?(cao|thấp)',s)
  if m and m[1]!=m[2]:return answer(q,'True' if m[1]=='cao' else 'False','verified_v214_rule',{'block_id':'b00394','pdf_pages':[80],'condition':'explicit textbook CSMA/CA example'},record='csma_ca.example.dominance')
  return {'status':'unsupported'}
 if kind!='single_choice' or set(opts)!=set('ABCD'):return {'status':'unsupported'}
 records={r['id']:r for p,r in PATTERNS if p.fullmatch(s)}
 if len(records)!=1:return {'status':'unsupported' if not records else 'ambiguous_scope'}
 r=next(iter(records.values()))
 if any(DANGEROUS.search(x) for x in opts.values()):return {'status':'unsupported_option'}
 try:
  if r['kind']=='number':
   vals={a:number(x,r['unit']) for a,x in opts.items()};hits=[a for a,v in vals.items() if v==F(r['value'])]
  else:
   aliases={norm(x) for x in [r['value'],*r['aliases']]};vals={a:norm(x) for a,x in opts.items()};hits=[a for a,v in vals.items() if v in aliases]
   # Avoid composite claims; only short atomic option phrases.
   if any(len(x.split())>6 or re.search(r'[,;]|\b(?:và|hoặc|không|chỉ)\b',x) for x in vals.values()):return {'status':'unsupported_option'}
  if len(set(vals.values()))!=4 or len(hits)!=1:return {'status':'ambiguous_or_unmatched'}
  return answer(q,hits[0],'verified_v214_fact',r['source'],record=r['id'],value=r['value'],unit=r['unit'])
 except (ValueError,ZeroDivisionError,DecimalException):return {'status':'unsupported_quantity'}
