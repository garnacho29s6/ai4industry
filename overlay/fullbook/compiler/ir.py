"""Typed, source-bound quantities. Spans refer to the exact supplied matching stem."""
from fractions import Fraction
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid', frozen=True, strict=True)

class Slot(Strict):
    role:str=Field(min_length=1,max_length=64)
    value:str=Field(min_length=1,max_length=80)
    unit:str=Field(min_length=1,max_length=30)
    semantic:str=Field(min_length=1,max_length=64)
    entity:str=Field(min_length=1,max_length=64)
    start:int=Field(ge=0)
    end:int=Field(gt=0)
    text:str=Field(min_length=1,max_length=160)
    @model_validator(mode='after')
    def check(self):
        if not re.fullmatch(r'-?\d{1,40}(?:/\d{1,40})?',self.value):raise ValueError('canonical rational required')
        if self.end<=self.start or abs(Fraction(self.value))>10**25:raise ValueError('slot range')
        return self

class Evidence(Strict):
    condition:str
    state:Literal['PASS','FAIL','UNKNOWN']
    start:int|None=None
    end:int|None=None
    text:str|None=None

class ReasoningIR(Strict):
    version:Literal['1.0']='1.0'
    stem:str=Field(min_length=1,max_length=1500)
    formula_id:str
    target:str
    entity:str
    slots:tuple[Slot,...]
    conditions:tuple[Evidence,...]=()
    route:Literal['natural','explicit','inverse','graph']='natural'
    @model_validator(mode='after')
    def bind(self):
        from .units import parse,base_unit
        roles=set();spans=[]
        for s in self.slots:
            if s.role in roles or s.entity!=self.entity or self.stem[s.start:s.end]!=s.text:raise ValueError('unbound or duplicate slot')
            if s.unit!=base_unit(s.semantic) or parse(s.text,s.semantic)[0]!=Fraction(s.value):raise ValueError('unverified slot value/unit')
            if any(s.start<b and a<s.end for a,b in spans):raise ValueError('overlapping spans')
            spans.append((s.start,s.end));roles.add(s.role)
        for c in self.conditions:
            if c.state=='PASS' and (c.start is None or c.end is None or not c.text or self.stem[c.start:c.end]!=c.text):raise ValueError('unbound condition')
        return self
