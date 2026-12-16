"""Read-only source-bound relationship/table access. v3 contract is intentionally versioned.
An absent edge is UNKNOWN. No automatic transitive closure, no prompt injection.
"""
import networkx as nx
from functools import lru_cache
from .constraints import State
from ..knowledge_api import table_cell, fact_evidence, diagram_evidence
from ..bridge import load,source_state

@lru_cache(maxsize=1)
def evidence_index():
    tables={r['id']:r for r in load('table_inventory.json')}
    diagrams={r['id']:r for r in load('diagram_inventory.json')}
    return tables,diagrams

def checked_cell(table_id,row,col,binding):
    cell=table_cell(table_id,row,col)
    # Independent comparison alone is not permission to make an automatic decision.
    return {'evidence':cell,'binding':source_state(cell['source'],binding),'automatic_answer_allowed':False}

class Relationships:
    def __init__(self,records):
        if len(records)>10000:raise ValueError('relationship size')
        self.graph=nx.MultiDiGraph();ids=set()
        for r in records:
            required={'id','subject','predicate','object','scope','conditions','source','verification_status','polarity'}
            if not required<=set(r) or r['id'] in ids or r['polarity'] not in ('positive','negative'):raise ValueError('edge schema')
            if not isinstance(r['conditions'],list) or not isinstance(r['source'],dict):raise ValueError('edge conditions/source')
            ids.add(r['id']);self.graph.add_edge(r['subject'],r['object'],key=r['id'],**r)
    def query(self,subject,predicate,obj,scope,condition_states,binding):
        states=[];sources=[]
        for r in self.graph.get_edge_data(subject,obj,default={}).values():
            if r['predicate']!=predicate or r['scope']!=scope or r['verification_status']!='verified':continue
            if source_state(r['source'],binding)=='handoff_only_unbound' or any(condition_states.get(k)!=State.PASS for k in r['conditions']):continue
            states.append(State.PASS if r['polarity']=='positive' else State.FAIL);sources.append(r['source'])
        result=states[0] if states and len(set(states))==1 else State.UNKNOWN
        return result,sources

def diagram_reference(asset_id,binding):
    d=diagram_evidence(asset_id)
    return {'evidence':d,'binding':source_state(d['source'],binding),'automatic_answer_allowed':False}


def verify_propositions(relationships,options,question_type,binding,condition_states):
    """Structured propositions only; no LLM-generated assertion is accepted as a fact.
    Each option is evaluated independently and unknown blocks selection. Caller binds
    proposition text/negation from the question; v3 parser is not part of this adapter.
    """
    from .constraints import negate
    from .matching import verify_options
    states={};evidence={}
    for label,p in options.items():
        if set(p)!={'subject','predicate','object','scope','negated'} or type(p['negated']) is not bool:raise ValueError('proposition schema')
        state,source=relationships.query(p['subject'],p['predicate'],p['object'],p['scope'],condition_states,binding)
        states[label]=negate(state) if p['negated'] else state;evidence[label]=source
    return {'candidate':verify_options(states,question_type),'states':{k:v.value for k,v in states.items()},'evidence':evidence,'automatic_answer_allowed':False}

class DiagramGraph:
    """Per-asset verified relation graph. Positions are normalized [0,1] bounds.
    No spatial facts are fabricated from OCR captions or empty graphs.
    """
    def __init__(self,asset_id,objects,edges,binding):
        info=diagram_reference(asset_id,binding)
        self.bound=asset_id in binding['matched_assets'];self.asset_id=asset_id
        if len(objects)>256 or len(edges)>1024:raise ValueError('diagram budget')
        self.objects={};self.graph=nx.MultiDiGraph()
        for item in objects:
            if set(item)!={'id','label','bbox'} or item['id'] in self.objects:raise ValueError('diagram object schema')
            box=item['bbox']
            if len(box)!=4 or not (0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1):raise ValueError('diagram bbox')
            self.objects[item['id']]=item;self.graph.add_node(item['id'],**item)
        for edge in edges:
            if set(edge)!={'subject','predicate','object','verification_status','polarity'} or edge['subject'] not in self.objects or edge['object'] not in self.objects or edge['polarity'] not in ('positive','negative'):raise ValueError('diagram edge schema')
            self.graph.add_edge(edge['subject'],edge['object'],**edge)
    def query(self,a,p,b):
        if not self.bound:return State.UNKNOWN
        states={State.PASS if e['polarity']=='positive' else State.FAIL for e in self.graph.get_edge_data(a,b,default={}).values() if e['predicate']==p and e['verification_status']=='verified'}
        return next(iter(states)) if len(states)==1 else State.UNKNOWN
