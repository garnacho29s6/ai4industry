"""Reference read-only evidence API. No automatic option matching, routing or LLM call."""
import json
from copy import deepcopy
from pathlib import Path
from functools import lru_cache
BASE=Path(__file__).parent
@lru_cache(maxsize=None)
def _load(name):
    return json.loads((BASE/name).read_text(encoding='utf-8'))
def table_cell(table_id,row_index,column_index):
    if type(row_index) is not int or type(column_index) is not int or min(row_index,column_index)<0:
        raise ValueError('explicit nonnegative row and column indices required')
    tables=[x for x in _load('table_inventory.json') if x['id']==table_id]
    if len(tables)!=1: raise ValueError('unknown table')
    t=tables[0]
    try: value=t['rows'][row_index][column_index]
    except IndexError: raise ValueError('cell out of range') from None
    return {'table_id':table_id,'row_index':row_index,'column_index':column_index,'raw_value':value,'column_header':t['rows'][0][column_index],'row_context':list(t['rows'][row_index]),'source':deepcopy(t['source']),'caption':t['caption'],'status':t['cell_status'][row_index][column_index],'table_status':t['status'],'independent_comparison':t['independent_comparison'][row_index][column_index],'review_notes':deepcopy(t.get('review_notes',[])),'automatic_answer_allowed':False}
def fact_evidence(entity,attribute):
    """Exact keys, possibly multiple records; caller must resolve conditions/qualifiers. No guessing."""
    return [deepcopy(x) for x in _load('fact_bank.json') if x['entity']==entity and x['attribute']==attribute]
def diagram_evidence(asset_id):
    found=[x for x in _load('diagram_inventory.json') if x['id']==asset_id]
    if len(found)!=1: raise ValueError('unknown asset')
    return deepcopy(found[0])
