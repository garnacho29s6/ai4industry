"""Trusted symbolic equations compiled once. No parsing untrusted expressions or per-request solve()."""
from fractions import Fraction as F
from functools import lru_cache
from .registry import reference as run
# SI bit-based formulas, all exact rational families. Only registered one-unknown inverses.
SPECS={
 'frame_time':('time',{'payload':'information','overhead':'information','rate':'bit_rate'},'time'),
 'bit_time':('time',{'rate':'bit_rate'},'time'),
 'prop_delay':('time',{'length':'distance','speed':'speed'},'time'),
 'bit_rate':('rate',{'baud':'symbol_rate','bits_per_symbol':'count'},'bit_rate'),
 'total_delay':('time',{'frame_time':'time','propagation':'time','other_delay':'time'},'time'),
 'ber':('ratio',{'errors':'count','total_bits':'count'},'ratio'),
 'residual_error':('ratio',{'undetected_frames':'count','total_frames':'count'},'ratio'),
 'mtbf':('time',{'frame':'information','rate':'bit_rate','residual':'ratio'},'time'),
 'bus_utilization':('ratio',{'useful_time':'time','total_time':'time'},'ratio'),
 'termination_current':('current',{'voltage':'voltage','resistance':'resistance'},'current'),
}
@lru_cache(maxsize=1)
def compiled():
    import sympy as s
    equations={}
    for fid,(out,roles,_) in SPECS.items():
        v={k:s.Symbol(k,real=True) for k in [*roles,out]};get=v.__getitem__
        a=lambda k:get(k)
        expr={
          'frame_time':lambda:(a('payload')+a('overhead'))/a('rate'),
          'bit_time':lambda:1/a('rate'), 'prop_delay':lambda:a('length')/a('speed'),
          'bit_rate':lambda:a('baud')*a('bits_per_symbol'),
          'total_delay':lambda:a('frame_time')+a('propagation')+a('other_delay'),
          'ber':lambda:a('errors')/a('total_bits'),
          'residual_error':lambda:a('undetected_frames')/a('total_frames'),
          'mtbf':lambda:a('frame')/(a('rate')*a('residual')),
          'bus_utilization':lambda:a('useful_time')/a('total_time'),
          'termination_current':lambda:a('voltage')/a('resistance')
        }[fid]()
        eq=a(out)-expr;sols={}
        for target in v:
            sol=s.solve(eq,v[target],simplify=False)
            if len(sol)==1 and sol[0].free_symbols<=set(v.values())-{v[target]}:sols[target]=sol[0]
        equations[fid]=(v,sols)
    return equations

def inverse(fid,target,known):
    from .units import base_unit
    import sympy as s
    out,roles,out_sem=SPECS[fid];dims={**roles,out:out_sem};v,sols=compiled()[fid]
    if target not in sols or set(known)!=set(v)-{target}:raise ValueError('missing/extra inverse inputs')
    vals={k:F(x) for k,x in known.items()}
    if any(abs(x)>10**20 or x.denominator>10**20 for x in vals.values()):raise ValueError('inverse budget')
    expr=sols[target].subs({v[k]:s.Rational(str(n)) for k,n in vals.items()},simultaneous=True)
    if expr.is_Rational is not True:raise ValueError('nonunique/nonfinite solution')
    result=F(str(expr));vals[target]=result
    if any(dims[k]=='count' and (n.denominator!=1 or n<0) for k,n in vals.items()):raise ValueError('nonintegral count')
    if any(dims[k]=='information' and (n.denominator!=1 or n<0) for k,n in vals.items()):raise ValueError('nonintegral bits')
    if fid=='frame_time' and vals['payload']+vals['overhead']<=0:raise ValueError('empty frame')
    if fid=='prop_delay' and not 0<vals['speed']<=300000000:raise ValueError('propagation speed')
    args={k:(int(vals[k]) if sem=='count' else [vals[k],base_unit(sem)]) for k,sem in roles.items()}
    # Domain is checked by reference engine and full forward substitution.
    ref=run(fid,args)
    if ref['exact_fraction'] is None or F(ref['exact_fraction'])!=vals[out]:raise ValueError('forward validation failed')
    return {'value':str(result),'semantic':dims[target],'forward':ref,'automatic_answer_allowed':False}
