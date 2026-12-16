"""Additive source-only audit. Audit is not independent human review or runtime authorization."""
import hashlib,json,re
from collections import Counter
from dataclasses import replace
from fullbook.bridge import blocks,verify_bank
from fullbook.compiler.universal_knowledge import knowledge,eligible,Knowledge
from fullbook.compiler.universal_ir import Quantity
from fullbook.compiler.text_reasoning import issue_pages
from fullbook.compiler.contract import records
from .ontology295 import Catalogue

KINDS=('facts','relationships','table_cells','formulas','constraints')
REPAIRS={
 'b00577_r8_c2':('cd5bcf593475f0755cf2d0470d625f591f04e170d884cf793d951a1da5b5cb8f','3fae69d3aa63a5099bcf92b1506845c6e76194b916a72359f413bd890145d3be','−7 V','-7 V',105,'Bảng 2.3, VCM, Tối thiểu'),
 'b00586_r5_c2':('ff1d21a8a5e9bb2f2069be010ef5642c08fda671a3a609e141d443fa3479ed0c','916343728121c9b7f8590d4fbc09e9995ca06b155c036e89a2b1d226797e33c1','−1 V','-1 V',106,'Bảng 2.4, VOC, Tối thiểu, RLOAD=54 Ω'),
 'b00586_r7_c2':('487c9e12227cc0e6fa0dad7a5f85aa7eaeeb2a29874f0559fe6608a261c62abd','916343728121c9b7f8590d4fbc09e9995ca06b155c036e89a2b1d226797e33c1','−7 V','-7 V',106,'Bảng 2.4, VCM, Tối thiểu'),
}
def digest(r):return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def source_check(s):
    b=blocks();ids=s.get('block_ids',[]);pages=s.get('pdf_pages',[])
    return bool(ids and pages and all(i in b for i in ids) and set(pages)<=set(p for i in ids for p in b[i].get('pdf_pages',[])))
def repair(kb,binding):
    """Only normalize three visually reviewed signs. Raw source remains unchanged.
    Incomplete or mutated binding never makes the normalized quantity eligible."""
    rows=[];journal=[]
    for r in kb.rows.values():
        if r.kind=='facts' and r.id in REPAIRS:
            h,bh,old,new,page,note=REPAIRS[r.id];bid=r.source['block_ids'][0]
            if digest(r.raw)!=h or hashlib.sha256(blocks()[bid]['text'].encode()).hexdigest()!=bh or r.raw['value']!=old or r.raw['qualifier']!='minimum' or r.source['pdf_pages']!=[page]:raise ValueError('reviewed identity mismatch '+r.id)
            if eligible(r,binding):
                q=Quantity.read(new,'voltage');rows.append(replace(r,quantity=q,relation='minimum'))
                journal.append(dict(id=r.id,original=old,normalized=new,record_sha256=h,block_sha256=bh,pdf_page=page,location=note,conditions=list(r.conditions),review='visual inspection of pinned scan; typography normalization only',automatic_answer_allowed=False));continue
        rows.append(r)
    return Knowledge(rows),journal

def audit():
    verify_bank();kb=knowledge();b=blocks();binding={'matched_blocks':frozenset(b),'matched_assets':frozenset()};new,journal=repair(kb,binding)
    oldinv=Catalogue(kb).inventory(binding);inv=Catalogue(new).inventory(binding);ready={i for g in inv['rows'] if g['proof_group_ready'] for i in g['record_ids']};rows=[]
    for kind in KINDS:
        for i,r in records(kind).items():
            src=r.get('source',{});valid=source_check(src);issue=bool(set(src.get('pdf_pages',[]))&issue_pages());review=r.get('verification_status',r.get('review_status',r.get('status','unknown')));rec=new.rows.get((kind,i));ok=bool(rec and eligible(rec,binding));reasons=[]
            if not valid:reasons.append('source_mapping_requires_review')
            if issue:reasons.append('page_issue_requires_independent_review')
            if r.get('contradiction') or review in ('printed_conflict','printed_typo_preserved','unreadable_glyph','unspecified_in_diagram'):reasons.append('conflict_or_unreadable')
            if not ok:reasons.append('not_eligible_in_existing_source_gate')
            if kind=='facts' and rec.quantity is None:reasons.append('not_typed_numeric')
            if kind=='facts' and i not in ready:reasons.append('not_ready_complete_ontology_group')
            if kind in ('formulas','constraints'):reasons.append('reference_or_caller_assertion_not_new_proof')
            tier='quarantine' if not valid or issue or 'conflict_or_unreadable' in reasons else 'source_reviewed_candidate' if ok else 'review_required'
            if kind=='facts' and rec.quantity is None:
                v=str(r['value']);action='review_signed_magnitude' if '±' in v else 'review_unit_or_semantic_type' if re.search(r'\d',v) else 'review_textual_relation'
                if r.get('qualifier') in ('as_printed','example'):action='preserve_table_or_example_semantics'
            else:action='review_source_and_scope' if not ok else 'retain_existing_gate'
            rows.append(dict(kind=kind,id=i,tier=tier,source_mapping_valid=valid,source_issue=issue,legacy_review=review,existing_source_gate=ok,typed_quantity=bool(rec and rec.quantity is not None),offline_group_ready=kind=='facts' and i in ready,repair_applied=i in REPAIRS and any(j['id']==i for j in journal),reasons=reasons,next_action=action,source=src,record_sha256=digest(r),automatic_answer_allowed=False))
    return rows,journal,oldinv,inv,new,binding
