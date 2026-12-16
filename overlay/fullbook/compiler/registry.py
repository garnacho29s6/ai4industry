"""Single registry facade; reference math is not answer authorization.
Versioned adapter consumes v2 records today. v3 schema must be reviewed on delivery.
"""
from functools import lru_cache
from copy import deepcopy
from ..bridge import load
from ..formula_engine import run
from .constraints import State,all_of

@lru_cache(maxsize=1)
def _records():
    rows=load('formula_registry.json')
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('duplicate formula ID')
    return {r['id']:r for r in rows}

def describe(fid):return deepcopy(_records()[fid])

def ids():return tuple(_records())

def reference(fid,inputs):
    rec=_records()[fid]
    if rec['status']!='reference_tested' or set(inputs)!=set(rec['inputs']):raise ValueError('invalid reference call')
    # This facade is advisory, also for records with printed conflicts.
    return run(fid,inputs)

def gate(required,states):
    return all_of(states.get(key,State.UNKNOWN) for key in required)
