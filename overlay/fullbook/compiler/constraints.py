"""Open-world three-state logic. Only source-bound evidence can establish applicability."""
from enum import Enum
from fractions import Fraction as F
import time
class State(str,Enum):PASS='PASS';FAIL='FAIL';UNKNOWN='UNKNOWN'

def all_of(states):
    states=tuple(states)
    return State.FAIL if State.FAIL in states else State.UNKNOWN if State.UNKNOWN in states else State.PASS

def any_of(states):
    states=tuple(states)
    return State.PASS if State.PASS in states else State.UNKNOWN if State.UNKNOWN in states else State.FAIL

def negate(s):return {State.PASS:State.FAIL,State.FAIL:State.PASS,State.UNKNOWN:State.UNKNOWN}[s]

def compare(left,op,right):
    if left is None or right is None:return State.UNKNOWN
    a,b=F(left),F(right)
    funcs={'gt':lambda:a>b,'ge':lambda:a>=b,'lt':lambda:a<b,'le':lambda:a<=b,'eq':lambda:a==b,'ne':lambda:a!=b}
    if op not in funcs:raise ValueError('operator not allowed')
    return State.PASS if funcs[op]() else State.FAIL

def entail(facts,query,timeout_ms=100):
    """Exact rational linear assertions only: (symbol, op, rational). No arbitrary SMT strings.
    Inconsistent facts and missing backend -> UNKNOWN. Both entailment directions checked.
    """
    if len(facts)>32:return State.UNKNOWN
    try:import z3
    except ImportError:return State.UNKNOWN
    def expr(t):
        name,op,value=t
        if not isinstance(name,str) or not name.isidentifier() or len(name)>48:raise ValueError('symbol')
        n=F(value)
        if abs(n)>10**25 or n.denominator>10**25:raise ValueError('number budget')
        x=z3.Real(name);y=z3.RealVal(str(n));return {'gt':x>y,'ge':x>=y,'lt':x<y,'le':x<=y,'eq':x==y,'ne':x!=y}[op]
    s=z3.SolverFor('QF_LRA')
    s.add(*[expr(t) for t in facts]);q=expr(query)
    deadline=time.monotonic()+min(max(int(timeout_ms),1),100)/1000
    def check():
        remaining=int((deadline-time.monotonic())*1000)
        if remaining<1:return z3.unknown
        s.set(timeout=remaining);return s.check()
    if check()!=z3.sat:return State.UNKNOWN
    s.push();s.add(z3.Not(q));a=check();s.pop()
    if a==z3.unsat:return State.PASS
    s.push();s.add(q);b=check();s.pop()
    return State.FAIL if b==z3.unsat else State.UNKNOWN
