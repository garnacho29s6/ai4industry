"""Safe reference bridge for offline contract tests; not a Core executor or recognizer."""
import json,math
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
from .formula_engine import run
P=Path(__file__).parent/'v226'
@lru_cache(None)
def records(name):return {r['id']:r for r in json.loads((P/(name+'.json')).read_text())['records']}
def normalize(fid,values):
    """Explicit typed values only, no locale inference or semantic guessing."""
    r=records('formulas')[fid];out={};canonical={}
    if set(values)!=set(r['inputs']):raise ValueError('missing/extra slots')
    for k,s in r['inputs'].items():
        v=values[k];dt=s['datatype']
        if dt=='quantity':
            if not isinstance(v,(list,tuple)) or len(v)!=2 or type(v[0]) not in (int,float,Fraction) or not math.isfinite(v[0]):raise ValueError('explicit finite quantity required')
            n,u=v
            if u not in s['accepted_units']:raise ValueError('unit mismatch')
            val=Fraction(str(n))*Fraction(records('units')[u]['scale_exact'])
            if s['legacy_type']=='bits' and val.denominator!=1:raise ValueError('fractional bit')
            out[k]=[val,s['canonical_unit']];canonical[k]=val
        else:
            if dt=='integer' and (type(v)!=int or v<0):raise ValueError('nonnegative integer expected')
            if dt=='boolean' and type(v)!=bool:raise ValueError('boolean expected')
            out[k]=v;canonical[k]=v
    return out,canonical

def sympy_ast(node,variables,depth=0):
    import sympy as s
    if depth>40:raise ValueError('AST depth')
    if set(node)=={'const'}:
        v=node['const'];
        if not isinstance(v,str) or len(v)>30 or not v.lstrip('-').isdigit():raise ValueError('invalid integer')
        return s.Integer(v)
    if set(node)=={'var'}:
        if node['var'] not in variables:raise ValueError('unknown variable')
        return variables[node['var']]
    if set(node)!={'op','args'}:raise ValueError('unknown AST node')
    op=node['op'];funcs={'add':(2,s.Add),'sub':(2,lambda a,b:a-b),'mul':(2,s.Mul),'div':(2,lambda a,b:a/b),'pow':(2,s.Pow),'mod':(2,s.Mod),'neg':(1,lambda a:-a),'sqrt':(1,s.sqrt),'log2':(1,lambda a:s.log(a,2)),'asin':(1,s.asin),'atan':(1,s.atan),'floor':(1,s.floor),'ceil':(1,s.ceiling),'min':(2,s.Min),'max':(2,s.Max),'gt':(2,s.Gt),'ge':(2,s.Ge),'lt':(2,s.Lt),'le':(2,s.Le),'eq':(2,s.Eq),'ne':(2,s.Ne)}
    if op not in funcs or len(node['args'])!=funcs[op][0]:raise ValueError('operation/arity')
    return funcs[op][1](*(sympy_ast(a,variables,depth+1) for a in node['args']))
def as_symbolic(v):
    import sympy as s
    return s.Rational(str(v)) if type(v) in (int,float,Fraction) else v

def evaluate(fid,values):
    typed,canonical=normalize(fid,values)
    return run(fid,typed)

def inverse(fid,target,values,result):
    """Reference testing only: numeric coordinate result, supplied already normalized."""
    import sympy as s
    r=records('formulas')[fid];ops=[o for o in r['inverse_operations'] if o['target']==target]
    if len(ops)!=1:raise ValueError('inverse not registered')
    op=ops[0]
    if set(values)!=(set(op['required'])-{'result'}):raise ValueError('missing/extra inverse inputs')
    # Normalize individual slots via their actual declared units, not assumed SI.
    vals={}
    for k,v in values.items():
        sp=r['inputs'][k]
        if sp['datatype']=='quantity':
            if not isinstance(v,(list,tuple)) or len(v)!=2 or v[1] not in sp['accepted_units'] or type(v[0]) not in (int,float,Fraction):raise ValueError('invalid unit')
            vals[k]=s.Rational(str(v[0]))*s.Rational(records('units')[v[1]]['scale_exact'])
        else:
            if type(v)!=int:raise ValueError('integer required')
            vals[k]=s.Integer(v)
    if type(result) not in (int,float,Fraction):raise ValueError('numeric result required')
    vals['result']=s.Rational(str(result))
    # Evaluate actual substituted denominator before simplification, rejecting 0/0.
    def guard(n):
        for a in n.get('args',[]):guard(a)
        if n.get('op')=='div' and sympy_ast(n['args'][1],vals)==0:raise ValueError('zero denominator / ambiguous inverse')
    guard(op['expression_ast']);v=sympy_ast(op['expression_ast'],vals)
    if v.is_real is not True or v.is_finite is not True or not v.is_Rational:raise ValueError('non-rational/non-finite result; abstain')
    fv=Fraction(int(v.p),int(v.q));slot=r['inputs'][target]
    if slot['datatype']=='integer':
        if fv.denominator!=1:raise ValueError('nonintegral inverse')
        recovered=int(fv)
    else:recovered=[fv,slot['canonical_unit']]
    replay=evaluate(fid,{**values,target:recovered});got=replay['exact_fraction']
    if got is None or Fraction(got)!=Fraction(str(result)):raise ValueError('forward replay failed')
    return recovered
