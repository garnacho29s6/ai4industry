'''Additional PDF-reviewed formulas. Exact scoped grammar; reject ambiguous units and options.'''
import re
from fractions import Fraction as F
import calc_v211 as g
from knowledge_v214 import clean_stem,number
from ai4industry import policy
from decimal import DecimalException
import json
from pathlib import Path
RECORDS=json.loads(Path(__file__).with_name('reviewed_formulas.json').read_text())
# Each function has an explicit source, field units and domain in registry. No inferred defaults.
def count(v,unit):
 x=number(v,unit)
 if x.denominator!=1 or not 0<=x<=1000000:raise ValueError('count')
 return int(x)
def val(s,unit):
 if unit=='mA':
  m=re.fullmatch(r'\s*(\d{1,6}(?:[.,]\d{1,6})?)\s*(mA|A)\s*',s)
  if not m:raise ValueError('current')
  return F(m[1].replace(',','.'))*(1000 if m[2]=='A' else 1)
 if unit=='ký tự':
  m=re.fullmatch(r'\s*(\d{1,7})\s*(?:ký tự|kí tự)?\s*',s,re.I)
  if not m:raise ValueError('characters')
  return F(m[1])
 if unit=='ratio':return g.quantity(s,'ber')
 if unit in ('time','frequency'):
  units={'s':F(1),'ms':F(1,1000),'μs':F(1,1000000),'us':F(1,1000000),'ns':F(1,1000000000)} if unit=='time' else {'Hz':F(1),'kHz':F(1000),'MHz':F(1000000),'GHz':F(1000000000)}
  m=re.fullmatch(r'\s*(\d{1,12}(?:[.,]\d{1,12})?)\s*([A-Za-zμ]+)\s*',s.replace('µ','μ'))
  if not m or m[2] not in units:raise ValueError('unit case or dimension')
  return F(m[1].replace(',','.'))*units[m[2]]
 if unit=='voltage':
  m=re.fullmatch(r'\s*([+-]?\d{1,6}(?:[.,]\d{1,6})?)\s*(V|mV)\s*',s)
  if not m:raise ValueError('voltage')
  return F(m[1].replace(',','.'))/(1000 if m[2]=='mV' else 1)
 if unit=='address':
  m=re.fullmatch(r'\s*(\d{1,15})\s*(?:địa chỉ)?\s*',s,re.I)
  if not m:raise ValueError('address')
  return F(m[1])
 return number(s,unit)
N=r'\d{1,6}'
V=r'[+-]?\d{1,6}(?:[.,]\d{1,6})?\s*(?:mV|V)'
I=r'\d{1,6}(?:[.,]\d{1,6})?\s*(?:mA|A)'
T=r'\d{1,6}(?:[.,]\d{1,6})?\s*(?:ns|μs|µs|us|ms|s)'
HZ=r'\d{1,6}(?:[.,]\d{1,6})?\s*(?:Hz|kHz|MHz|GHz)'
P=[]
def add(id,pat,fn,unit):P.append((id,re.compile(pat,re.I),fn,unit))
add('ft2_total',rf'(?:theo |với )?mã FT2(?: trong giáo trình)?,? (?:có |cho )?({N}) byte dữ liệu[.,;]?\s*(?:tính |hỏi )?(?:tổng số bit|tổng chiều dài tính bằng bit)(?: của bức điện)?(?: là bao nhiêu)?\s*\?',lambda m:8*(int(m[1])+1) if 1<=int(m[1])<=15 else None,'bit')
add('ft2_payload',rf'(?:theo |với )?mã FT2(?: trong giáo trình)?,? (?:bức điện dài|tổng chiều dài) ({N}) bit[.,;]?\s*(?:tính |hỏi )?số byte dữ liệu(?: là bao nhiêu)?\s*\?',lambda m:int(m[1])//8-1 if 16<=int(m[1])<=128 and int(m[1])%8==0 else None,'byte')
add('mbp_current',rf'(?:đoạn mạng MBP|mạng MBP một đoạn) có ({N}) trạm[,;] mỗi trạm tiêu (?:thụ|hao) ({I})[,;] (?:dự trữ FDE|dòng dự trữ FDE) 9 mA[.,;]?\s*(?:tính )?tổng dòng (?:tiêu thụ|tiêu hao)(?: là bao nhiêu)?\s*\?',lambda m:int(m[1])*val(m[2],'mA')+9 if 1<=int(m[1])<=32 and val(m[2],'mA')>=10 else None,'mA')
add('modbus_ascii',rf'(?:khung|bức điện) Modbus ASCII có ({N}) (?:byte|octet) dữ liệu[.,;]?\s*(?:tính )?tổng số ký tự (?:ASCII )?(?:của khung|truyền đi)(?: là bao nhiêu)?\s*\?',lambda m:9+2*int(m[1]) if 0<=int(m[1])<=252 else None,'ký tự')
add('modbus_rtu',rf'(?:khung|bức điện) Modbus RTU có ({N}) (?:byte|octet) dữ liệu[.,;]?\s*(?:tính )?tổng số (byte) (?:của khung|truyền đi) \(không tính khoảng lặng\)(?: là bao nhiêu)?\s*\?',lambda m:(4+int(m[1]))*(8 if m[2].lower()=='bit' else 1) if 0<=int(m[1])<=252 else None,None)
add('modbus_rtu',rf'(?:khung|bức điện) Modbus RTU có ({N}) (?:byte|octet) dữ liệu[.,;]?\s*(?:tính )?tổng số (bit) của khung \(không tính khoảng lặng và bit đóng khung ký tự\)(?: là bao nhiêu)?\s*\?',lambda m:8*(4+int(m[1])) if 0<=int(m[1])<=252 else None,'bit')
add('modbus_gap',rf'(?:trong |với )?Modbus RTU[,;] (?:thời gian ký tự|thời gian một ký tự) (?:là |=\s*)({T})[.,;]?\s*(?:tính )?khoảng (?:lặng|yên lặng) tối thiểu giữa hai khung(?: là bao nhiêu)?\s*\?',lambda m:F(7,2)*val(m[1],'time') if val(m[1],'time')>0 else None,'time')
add('rz_frequency',rf'(?:mã hóa |mã )?RZ(?: có| với) tần số nhịp(?: bus)? (?:là |=\s*)({HZ})[.,;]?\s*(?:tính )?tần số (?:cao nhất|tối đa) của tín hiệu(?: là bao nhiêu)?\s*\?',lambda m:val(m[1],'frequency') if val(m[1],'frequency')>0 else None,'frequency')
add('vcm_average',rf'(?:theo |trong )?truyền dẫn chênh lệch đối xứng[,;] V_A\s*=\s*({V})[;,]\s*V_B\s*=\s*({V})[.,;]?\s*(?:tính )?(?:V_CM|điện áp chế độ chung)(?: là bao nhiêu)?\s*\?',lambda m:(val(m[1],'voltage')+val(m[2],'voltage'))/2,'voltage')
add('eth_preamble',rf'(?:mạng )?Ethernet 10 Mbit/s[,;] (?:tính )?thời gian truyền (?:7 byte mở đầu|56 bit mở đầu)(?: là bao nhiêu)?\s*\?',lambda m:F(56,10000000),'time')
add('eth_addresses',r'(?:theo giáo trình, )?Ethernet dùng 46 bit (?:để xác định|cho) địa chỉ (?:toàn cầu|cục bộ)[.,;]?\s*(?:tính )?số địa chỉ (?:tối đa|có thể có) (?:chính xác là bao nhiêu|là bao nhiêu)\s*\?',lambda m:2**46,'address')
# Source table conditions explicitly included, not assumed from protocol name.
add('rs422_transition',rf'RS-422 với R_T\s*=\s*100\s*Ω[,;] (?:chu kỳ bit|T_B)\s*=\s*({T})[.,;]?\s*(?:tính )?thời gian quá độ đầu ra tối đa(?: là bao nhiêu)?\s*\?',lambda m:val(m[1],'time')/10 if val(m[1],'time')>0 else None,'time')
add('rs485_transition',rf'RS-485 với R_LOAD\s*=\s*54\s*Ω[,;] C_LOAD\s*=\s*54\s*pF[,;] (?:chu kỳ bit|T_B)\s*=\s*({T})[.,;]?\s*(?:tính )?thời gian quá độ đầu ra tối đa(?: là bao nhiêu)?\s*\?',lambda m:val(m[1],'time')*F(3,10) if val(m[1],'time')>0 else None,'time')
add('can_frame',rf'(?:khung dữ liệu CAN|CAN khung dữ liệu) (chuẩn|mở rộng) có ({N}) byte dữ liệu[.,;]?\s*(?:tính )?tổng số bit (?:của khung )?\(không tính bit nhồi và khoảng cách giữa khung\)(?: là bao nhiêu)?\s*\?',lambda m:(44 if m[1].lower()=='chuẩn' else 64)+8*int(m[2]) if 0<=int(m[2])<=8 else None,'bit')
add('parity_2d',rf'(?:mã |phương pháp )?parity hai chiều[,;] (?:ma trận|khối) dữ liệu có ({N}) hàng và ({N}) cột[.,;]?\s*(?:tính )?tổng số bit sau khi thêm hàng và cột parity(?: là bao nhiêu)?\s*\?',lambda m:(int(m[1])+1)*(int(m[2])+1) if 1<=int(m[1])<=1000 and 1<=int(m[2])<=1000 else None,'bit')
add('beb_probability',rf'(?:theo |với )?BEB Ethernet[,;] hai trạm đã xung đột lần đầu[.,;]?\s*(?:tính )?xác suất (?:cả hai |hai trạm )?tiếp tục xung đột đến lần thứ ({N})(?: là bao nhiêu)?\s*\?',lambda m:F(1,2**sum(min(i,10) for i in range(1,int(m[1])))) if 2<=int(m[1])<=16 else None,'ratio')
def candidate(q):
 if q.get('description') or q.get('question_type')!='single_choice' or set(q.get('options',{}))!=set('ABCD') or policy.needs_vision(q):return {'status':'unsupported'}
 s=clean_stem(q['question']).strip().replace('µ','μ')
 if len(s)>550:return {'status':'unsupported'}
 try:
  for id,p,fn,unit in P:
   m=p.fullmatch(s)
   if not m:continue
   z=fn(m)
   if z is None:return {'status':'invalid_domain'}
   u=unit or m[2].lower()
   vals={a:val(o,u) for a,o in q['options'].items()};hits=[a for a,v in vals.items() if v==z]
   if len(set(vals.values()))!=4 or len(hits)!=1:return {'status':'ambiguous_or_unmatched'}
   return dict(status='solved',answer=hits[0],rule='verified_v214_formula_review',value=str(z),derivation=[{'formula':id,'target':RECORDS[id]['target'],'source':RECORDS[id]['source']}])
 except (ValueError,ZeroDivisionError,DecimalException,g.Unresolved,OverflowError):return {'status':'unsupported_quantity'}
 return {'status':'unsupported'}
