"""Graph-guided evidence navigation. Only exact bound eligible records.
Tables stay tables; never feed fabricated prose to the reader. No proof authority.
"""
import hashlib
from .universal_knowledge import eligible
from .universal_reasoner import applicable
from .constraints import State
from ..bridge import blocks
from .text_reasoning import issue_pages

def route(engine,plans,binding,deadline=None):
    import time
    out={}
    for label,ps in plans.items():
        items={}
        for p in ps:
            if deadline is not None and time.monotonic()>=deadline:return out
            rows=engine.kb.properties.get((p.q.entity,p.q.attribute,p.q.scope),())
            for r in rows:
                if deadline is not None and time.monotonic()>=deadline:return out
                if applicable(r,p.states())!=State.PASS or not eligible(r,binding):continue
                for bid in r.source.get('block_ids',[]):
                    b=blocks().get(bid,{})
                    if bid not in binding.get('matched_blocks',()) or not b.get('text') or not b.get('pdf_pages') or b.get('blocked') or b.get('source_issue') or set(b['pdf_pages'])&issue_pages():continue
                    key=(bid,r.id)
                    if key in items:continue
                    kind=b.get('kind');mapping=b.get('page_mapping_status')
                    reader_ok=kind=='paragraph' and 40<=len(b['text'])<=1500 and mapping in ('human_approved','ocr_page_corroborated','scan_page_confirmed')
                    items[key]={'source':bid,'record':r.id,'entity':r.entity,'attribute':r.attribute,'scope':r.scope,'conditions':list(r.conditions),'kind':kind,'pdf_pages':b['pdf_pages'],'page_mapping_status':mapping,'block_sha256':hashlib.sha256(b['text'].encode()).hexdigest(),'reader_eligible':reader_ok,'navigation_only':True,'automatic_answer_allowed':False}
                    if kind=='table':
                        if len(b['text'])<=2000:items[key]['table_text']=b['text']
                        if r.raw.get('table_cell'):items[key]['table_cell']=r.raw['table_cell']
        # Deterministic: tables first for explicit structured numerical facts, then paragraphs.
        out[label]=sorted(items.values(),key=lambda x:(x['kind']!='table',not x['reader_eligible'],x['source'],x['record']))[:12]
    return out
