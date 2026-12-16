"""DEV2.7 typed, closed expression algebra. No model outputs become evidence."""
from dataclasses import dataclass
from fractions import Fraction
from typing import Union
from .units import parse

OPS=frozenset(('eq','ne','ge','gt','le','lt','minimum','maximum','range','witness'))
KINDS=('voltage','current','resistance','distance','time','bit_rate','bandwidth','symbol_rate','speed','information','load','snr_db','ratio','count')

def bounded_text(s,limit=400):
    if not isinstance(s,str) or not 0<len(s.strip())<=limit:raise ValueError('invalid text field')
    return s.strip()

@dataclass(frozen=True)
class Quantity:
    semantic:str
    value:Fraction
    def __post_init__(self):
        if self.semantic not in KINDS or type(self.value) is not Fraction or abs(self.value)>10**25 or self.value.denominator>10**25:raise ValueError('invalid quantity')
    @classmethod
    def read(cls,text,semantic):
        v,_=parse(bounded_text(text,80),semantic);return cls(semantic,Fraction(v))

@dataclass(frozen=True)
class NumericClaim:
    entity:str
    attribute:str
    scope:str|None
    relation:str
    value:Quantity|tuple[Quantity,Quantity]
    def __post_init__(self):
        bounded_text(self.entity);bounded_text(self.attribute)
        if self.scope is not None:bounded_text(self.scope)
        if self.relation not in OPS:raise ValueError('numeric relation')
        if self.relation=='range':
            if type(self.value) is not tuple or len(self.value)!=2 or any(type(x)is not Quantity for x in self.value) or self.value[0].semantic!=self.value[1].semantic or self.value[0].value>self.value[1].value:raise ValueError('range shape')
        elif type(self.value)is not Quantity:raise ValueError('scalar required')

@dataclass(frozen=True)
class EdgeClaim:
    entity:str
    predicate:str
    object:str|int
    scope:str
    def __post_init__(self):
        bounded_text(self.entity);bounded_text(self.predicate,80);bounded_text(self.scope)
        if type(self.object)is str:bounded_text(self.object)
        elif type(self.object)is not int:raise ValueError('object type')

@dataclass(frozen=True)
class TableClaim:
    table_id:str
    row:int
    column:int
    header:str
    row_context:tuple
    value:str
    def __post_init__(self):
        bounded_text(self.table_id);bounded_text(self.header);bounded_text(self.value)
        if type(self.row)is not int or type(self.column)is not int or min(self.row,self.column)<0:raise ValueError('coordinates')
        if type(self.row_context)is not tuple or not 1<=len(self.row_context)<=64 or any(type(x)is not str or len(x)>1000 for x in self.row_context):raise ValueError('row context')

@dataclass(frozen=True)
class Logic:
    op:str
    args:tuple
    def __post_init__(self):
        if self.op not in ('not','and','or') or type(self.args)is not tuple or not (len(self.args)==1 if self.op=='not' else 2<=len(self.args)<=4):raise ValueError('logic shape')
        if any(type(a) not in (NumericClaim,EdgeClaim,TableClaim,Logic) for a in self.args):raise ValueError('unknown expression')

Expression=Union[NumericClaim,EdgeClaim,TableClaim,Logic]
