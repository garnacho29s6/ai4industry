"""Semantic unit firewall: exact Fraction first, Pint independent dimensional check."""
import re
from fractions import Fraction as F
from functools import lru_cache
from ..formula_engine import UNITS
# Semantic roles deliberately distinguish baud, Hz and bit/s despite related dimensions.
EXTRA={'bits':'bit','bytes':'byte','octet':'byte','octets':'byte','bps':'bit/s','micro giây':'us','micro giay':'us','giây':'s','giay':'s','km/s':'km/s','Gbps':'Gbit/s'}
NUM=r'[+-]?\d{1,10}(?:[.,]\d{1,10})?(?:(?:\s*[×xX*·]\s*10\s*\^\s*|[eE])[+-]?\d{1,2})?'
UNIT=r'(?:Mbit/s|Gbit/s|kbit/s|bit/s|Mbps|Gbps|kbps|bps|MB/s|Mb/s|km/s|m/s|micro\s+giây|micro\s+giay|giây|giay|bytes?|octets?|bits?|kbaud|Mbaud|baud|MHz|kHz|Hz|ms|[µμu]s|ns|s|km|mm|m|mV|V|mA|uA|A|kΩ|Ω|ohm|UL|dB|%)'
Q=NUM+r'\s*'+UNIT
SEM={'information':'bits','bit_rate':'rate','time':'time','distance':'length','speed':'speed','bandwidth':'freq','symbol_rate':'freq','ratio':'scalar','snr_db':'db','count':'int','voltage':'voltage','current':'current','resistance':'resistance','load':'load','byte_count':'bits','bit_count':'bits'}
PINT_NAMES={'bit':'bit','byte':'byte','bit/s':'bit/second','kbit/s':'kilobit/second','Mbit/s':'megabit/second','Gbit/s':'gigabit/second','kbps':'kilobit/second','Mbps':'megabit/second','MB/s':'megabyte/second','Mb/s':'megabit/second','s':'second','ms':'millisecond','ns':'nanosecond','us':'microsecond','µs':'microsecond','μs':'microsecond','Hz':'hertz','kHz':'kilohertz','MHz':'megahertz','m':'meter','km':'kilometer','mm':'millimeter','m/s':'meter/second','km/s':'kilometer/second','V':'volt','mV':'millivolt','A':'ampere','mA':'milliampere','uA':'microampere','Ω':'ohm','ohm':'ohm','kΩ':'kiloohm'}
BASE={'bits':'bit','rate':'bit/second','time':'second','freq':'hertz','length':'meter','speed':'meter/second','voltage':'volt','current':'ampere','resistance':'ohm'}
@lru_cache(maxsize=1)
def pint_registry():
    try:
        import pint
    except ImportError:return None
    return pint.UnitRegistry()

def number(s):
    s=s.strip();m=re.fullmatch(r'([+-]?\d{1,10}(?:[.,]\d{1,10})?)(?:(?:\s*[×xX*·]\s*10\s*\^\s*|[eE])([+-]?\d{1,2}))?',s)
    if not m:raise ValueError('number syntax')
    if re.fullmatch(r'[+-]?[1-9]\d{0,2}[.,]\d{3}',m[1]):raise ValueError('ambiguous thousands/decimal separator')
    exp=int(m[2] or 0)
    if abs(exp)>20:raise ValueError('exponent budget')
    return F(m[1].replace(',','.'))*F(10)**exp

def parse(text,semantic):
    text=text.strip()
    if semantic=='symbol_bits':
        m=re.fullmatch(r'('+NUM+r')\s*(?:bit(?:/symbol|/ký hiệu|/nhịp)?)?',text)
        if not m:raise ValueError('symbol bit count syntax')
        n=number(m[1]);
        if n.denominator!=1 or n<1:raise ValueError('invalid symbol bit count')
        return n,'bit/symbol'
    if semantic=='load':
        frac=re.fullmatch(r'([0-9]{1,8})\s*/\s*([0-9]{1,8})\s*UL',text)
        if frac:
            if int(frac[2])==0:raise ValueError('zero load divisor')
            return F(int(frac[1]),int(frac[2])),'UL'
    m=re.fullmatch('('+NUM+r')\s*('+UNIT+r')?',text)
    if not m:raise ValueError('quantity syntax')
    v=number(m[1]);u=EXTRA.get(m[2],m[2]) or '1'
    if semantic=='count':
        if u!='1' or v.denominator!=1:raise ValueError('integer count')
        return v,'1'
    if semantic=='ratio' and u=='%':return v/100,'1'
    if semantic=='bandwidth' and u not in ('Hz','kHz','MHz'):raise ValueError('bandwidth is not baud')
    if semantic=='symbol_rate' and u not in ('baud','kbaud','Mbaud'):raise ValueError('symbol rate')
    if semantic=='bit_rate' and u=='MB/s':raise ValueError('byte rate requires explicit conversion policy')
    dim=SEM[semantic];d,k=({'km/s':('speed',1000),'mm':('length',F(1,1000))}|UNITS).get(u,('',0))
    if d!=dim:raise ValueError('semantic unit mismatch')
    si=v*k
    if semantic in ('byte_count','bit_count'):
        if semantic=='byte_count':
            if u!='byte':raise ValueError('byte field count requires explicit byte unit')
            si/=8
        if si.denominator!=1 or si<0:raise ValueError('integer field size')
    # Pint does not establish technical semantics; it cross-checks only physical conversion.
    if u in PINT_NAMES and dim in BASE:
        reg=pint_registry()
        if reg is not None:
            a=reg.Quantity(float(v),PINT_NAMES[u]).to(BASE[dim]).magnitude
            if abs(a-float(v*k))>max(abs(float(v*k))*1e-10,1e-30):raise ValueError('Pint conversion disagreement')
    return si,u

def base_unit(semantic):
    return {'information':'bit','bit_rate':'bit/s','time':'s','distance':'m','speed':'m/s','bandwidth':'Hz','symbol_rate':'baud','ratio':'1','snr_db':'dB','count':'1','voltage':'V','current':'A','resistance':'Ω','load':'UL','byte_count':'byte','bit_count':'bit'}[semantic]
