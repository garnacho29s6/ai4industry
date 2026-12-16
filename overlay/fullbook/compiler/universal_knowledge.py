"""DEV2.7 data-driven knowledge index; preserves original authorization and provenance.
Unreviewed paragraph mining is navigation only, NEVER inserted into proof index.
"""
import re,hashlib,json
import networkx as nx
from collections import defaultdict,Counter
from functools import lru_cache
from dataclasses import dataclass
from .contract import records,verify
from . import text_reasoning as tr
from .universal_ir import Quantity,KINDS
from ..bridge import blocks,norm,source_state

REVIEW={'facts':{'visual_semantic_match','source_scoped_typed_reference'},'relationships':{'reviewed_against_KB_transcription','visual_page_reviewed'},'table_cells':{'exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed'}}
QUAL={'eq':'eq','exact':'eq','minimum':'minimum','maximum':'maximum','ge':'ge','strict_upper_bound':'lt','between':'range'}

@dataclass(frozen=True)
class Record:
    kind:str; id:str; entity:str|None; attribute:str|None; scope:str|None
    relation:str|None; quantity:object; conditions:tuple; exceptions:tuple
    source:dict; raw:dict
    @property
    def automatic_answer_allowed(self):return False

def scalar(v,unit):
    if type(v) not in (str,int,float):return None
    if type(v)is str and len(v)>100:return None
    if unit is None and type(v) in (int,float):return None # missing unit is not automatically count
    if unit=='1':
        try:return Quantity.read(str(v),'ratio')
        except (ValueError,KeyError,ArithmeticError):return None
    text=str(v) if unit is None else str(v)+' '+str(unit)
    possible=[]
    for dim in KINDS:
        if dim in ('count','ratio'):continue
        try:possible.append(Quantity.read(text,dim))
        except (ValueError,KeyError,ArithmeticError):pass
    return possible[0] if len(possible)==1 else None

def fact_scalar(v,u,r):
    # Explicit typed reference counts only: do not infer count from an arbitrary missing unit.
    if u is None and r.get('verification_status')=='source_scoped_typed_reference' and re.fullmatch(r'(?:.* count|total stations|stations per segment|repeaters|backoff slots|ASCII characters per byte)',r.get('attribute',''),re.I) and type(v)is int and v>=0:
        return Quantity.read(str(v),'count')
    return scalar(v,u)

def typed_fact(r):
    relation=QUAL.get(r.get('qualifier'));v=r.get('value');u=r.get('unit')
    if not relation:return None,None
    if relation=='range':
        if type(v)is not list or len(v)!=2:return None,None
        a,b=(fact_scalar(x,u,r) for x in v)
        return (relation,(a,b)) if a and b and a.semantic==b.semantic and a.value<=b.value else (None,None)
    if type(v)is list:
        if len(v)!=1:return None,None
        v=v[0]
    value=fact_scalar(v,u,r)
    return (relation,value) if value is not None else (None,None)

def adapt(kind,r):
    e=r.get('entity') if kind in ('facts','constraints') else r.get('subject') if kind=='relationships' else None
    a=r.get('attribute') if kind in ('facts','constraints') else r.get('predicate') if kind=='relationships' else None
    rel,val=typed_fact(r) if kind=='facts' else (None,None)
    return Record(kind,r['id'],e if isinstance(e,str) else None,a if isinstance(a,str) else None,r.get('scope'),rel,val,tuple(r.get('conditions',r.get('prerequisites',[]))),tuple(r.get('exceptions',[])),r.get('source',{}),r)

class Knowledge:
    def __init__(self,rows):
        self.graph=nx.MultiDiGraph();self.rows={};self.properties=defaultdict(list);self.edges=defaultdict(list);self.entities=defaultdict(set)
        for r in rows:
            key=(r.kind,r.id)
            if key in self.rows:raise ValueError('duplicate record')
            self.rows[key]=r
            if r.entity:
                self.entities[norm(r.entity)].add(r.entity)
                self.graph.add_edge(('entity',r.entity),('record',r.kind,r.id),key='record',relation=r.attribute,scope=r.scope)
            else:self.graph.add_node(('record',r.kind,r.id))
            if r.kind=='relationships':self.graph.add_edge(('record',r.kind,r.id),('object',json.dumps(r.raw['object'],ensure_ascii=False,sort_keys=True)),key='object',predicate=r.attribute)
            if r.kind=='facts' and r.entity and r.attribute:self.properties[(r.entity,r.attribute,r.scope)].append(r)
            if r.kind=='relationships':self.edges[(r.entity,r.attribute,json.dumps(r.raw['object'],ensure_ascii=False,sort_keys=True),r.scope)].append(r)
    def entity(self,text):
        values=self.entities.get(norm(text),set())
        return next(iter(values)) if len(values)==1 else None
    def attributes(self,entity):return sorted({a for e,a,s in self.properties if e==entity},key=lambda x:(-len(x),x))
    def scopes(self,entity,attribute):return sorted({s for e,a,s in self.properties if (e,a)==(entity,attribute)},key=lambda v:(v is not None,str(v)))
    def inventory(self):
        return {'counts':dict(Counter(r.kind for r in self.rows.values())),'entities':len(self.entities),'numeric_typed':sum(r.quantity is not None for r in self.rows.values()),'automatic_authorized':0,'graph_nodes':self.graph.number_of_nodes(),'graph_edges':self.graph.number_of_edges(),'numeric_typed_entities':sorted({r.entity for r in self.rows.values() if r.quantity is not None})}

@lru_cache(maxsize=1)
def knowledge():
    verify();return Knowledge(adapt(kind,r) for kind in ('facts','relationships','table_cells','constraints') for r in records(kind).values())

def eligible(r,binding):
    # Never use asset-only evidence for a text proof; require all source blocks.
    if r.kind not in REVIEW or r.raw.get('asset_id') or r.raw.get('contradiction'):return False
    if r.raw.get('automatic_answer_allowed') is not False:return False
    ids=set(r.source.get('block_ids',[]));pages=set(r.source.get('pdf_pages',[]))
    if not ids or not pages or not ids<=set(binding.get('matched_blocks',())) or pages & tr.issue_pages():return False
    item=tr._compact(r.kind,r.raw,binding,0)
    if item['blocked'] or item['source_issue'] or item['review_status'] not in REVIEW[r.kind] or item['binding']!='runtime_block_match':return False
    if r.kind=='facts' and r.raw.get('table_cell'):
        c=r.raw['table_cell'];cell=tr.exact_cell(c['table_id'],c['row_index_0based'],c['column_index_0based'],binding)
        if cell['state']!='PASS' or str(cell['evidence']['data']['value'])!=str(r.raw['value']):return False
    return True

def mine_paragraphs(limit=5000):
    """Generic whole-book candidate extraction, no inference authorization."""
    from .units import Q
    pattern=re.compile(r'(?P<property>[^,;:!?\n]{4,100}?)\s+(?P<rel>tối đa là|tối thiểu là|tối đa|tối thiểu|ít nhất|nhiều nhất|bằng|là|có thể xuống tới)\s+(?P<value>'+Q+r')(?![\w/])',re.I)
    out=[]
    for bid,b in blocks().items():
        if b.get('kind')!='paragraph' or not b.get('heading_path') or not b.get('pdf_pages'):continue
        text=b.get('text','')
        for m in pattern.finditer(text):
            v=scalar(m['value'],None)
            if v is None:continue
            out.append({'block_id':bid,'pdf_pages':b['pdf_pages'],'heading_path':b['heading_path'],'start':m.start(),'end':m.end(),'quote':m.group(),'value':str(v.value),'semantic':v.semantic,'relation_surface':m['rel'],'block_sha256':hashlib.sha256(text.encode()).hexdigest(),'review_status':'unreviewed_candidate','source_issue':bool(set(b['pdf_pages'])&tr.issue_pages()),'automatic_answer_allowed':False})
            if len(out)>=limit:return out
    return out
