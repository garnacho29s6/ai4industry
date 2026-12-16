"""Cross-bank structural review + source-bound review sidecar. No status promotion.
Each unresolved item is retained, not inferred from absence or numerical similarity.
"""
from collections import Counter,defaultdict
from fullbook.compiler.contract import records
from audit296 import audit,digest
from global296 import catalogue,fingerprint
from verified297 import VerifiedKnowledge

def review_inventory(v=None):
    v=v or VerifiedKnowledge(); rows,j,old,inv,kb,binding=audit();by={(r['kind'],r['id']):r for r in rows};new=defaultdict(list)
    for e in v.entries:new[e['kind'],e['id']].append(e)
    facts=records('facts');rels=records('relationships');cells=records('table_cells');formulas=records('formulas');constraints=records('constraints')
    relation_groups=defaultdict(list);coords=defaultdict(list);items=[]
    for r in rels.values():
        # A negative relation (excludes) is not a negative instance of contains.
        # Only flag incompatible polarity for EXACTLY the same directed proposition/context.
        identity=digest([r['subject'],r['predicate'],r['object'],r['scope'],r['conditions'],r['exceptions']]);relation_groups[identity].append(r)
    clashes={r['id'] for rs in relation_groups.values() if len({r['polarity'] for r in rs})>1 for r in rs}
    for c in cells.values():coords[c['table_id'],c['row'],c['column']].append(c['id'])
    collisions={i for ids in coords.values() if len(ids)>1 for i in ids}
    used=Counter(i for f in formulas.values() for i in f['constraint_ids'])
    def add(kind,i,notes,details):
        a=by[kind,i];proofs=new[kind,i];status='reviewed_structured_advisory' if proofs else 'legacy_planner_advisory' if a['offline_group_ready'] else 'pending_review'
        items.append(dict(kind=kind,id=i,legacy_tier=a['tier'],source=a['source'],record_sha256=a['record_sha256'],structural_flags=notes,details=details,reviewed_entry_count=len(proofs),status=status,automatic_answer_allowed=False))
    for i,r in facts.items():
        a=by['facts',i];flags=list(a['reasons']);action=a['next_action']
        if r.get('qualifier')=='example':flags.append('example_not_universal');action='retain_example'
        if i in ('constraint_fact_modbus_address','constraint_fact_devicenet_mac'):flags.append('address_domain_not_station_count');action='review_address_type_and_reserved_values'
        add('facts',i,flags,{'entity':r['entity'],'attribute':r['attribute'],'qualifier':r.get('qualifier'),'next_action':'retain_exact_scoped_review' if new['facts',i] else action,'existing_gate_unchanged':True})
    for i,r in rels.items():
        flags=list(by['relationships',i]['reasons'])
        if r.get('contradiction') or r['polarity']=='conflict_not_boolean_negation':flags.append('explicit_conflict_not_negation')
        if r['polarity']=='negative_relation':flags.append('negative_relation_not_closed_world_negation')
        if i in clashes:flags.append('same_proposition_polarity_conflict')
        if r.get('asset_id'):flags.append('diagram_region_required')
        add('relationships',i,flags,{'polarity':r['polarity'],'predicate':r['predicate'],'scope':r['scope'],'no_inverse_or_transitive_inference':True})
    for i,r in cells.items():
        flags=list(by['table_cells',i]['reasons']);blank=r['value'] is None or not str(r['value']).strip()
        if blank:flags.append('blank_not_zero')
        if i in collisions or i!=f'{r["table_id"]}:{r["row"]}:{r["column"]}':flags.append('coordinate_collision_or_identity')
        if r['review_status'] in ('merged_or_derived_relation','derived_header','diagram_description'):flags.append('derived_not_independent_cell')
        add('table_cells',i,flags,{'blank':blank,'review_status':r['review_status'],'table_id':r['table_id'],'row':r['row'],'column':r['column']})
    for i,r in formulas.items():
        missing=sorted(set(r['constraint_ids'])-constraints.keys());related=sorted(set(r['related_formula_ids'])-formulas.keys());flags=list(by['formulas',i]['reasons'])
        if missing:flags.append('missing_constraint_reference')
        if related:flags.append('missing_formula_reference')
        if not r['domain_complete']:flags.append('domain_not_complete_reference_engine_required')
        add('formulas',i,flags,{'missing_constraint_ids':missing,'missing_related_formula_ids':related,'domain_complete':r['domain_complete'],'existing_execution_unchanged':True})
    for i,r in constraints.items():
        flags=list(by['constraints',i]['reasons']);status=r['verification_status']
        if status=='caller_assertion_not_semantic_proof':flags.append('caller_assertion_requires_evidence')
        if r.get('on_missing')!='UNKNOWN':flags.append('unexpected_missing_policy')
        add('constraints',i,flags,{'verification_status':status,'formula_reference_count':used[i],'missing_semantics':r.get('missing_semantics')})
    cards=catalogue(rows);oldhash=fingerprint(cards)
    # Sidecar joins to original IDs, not modified ranking text or catalogue fingerprint.
    sidecar={kind+':'+i:[{k:e[k] for k in ('entity','attribute','scope','context','dimension','mode','relation','note','source','record_sha256','automatic_answer_allowed')}|{'review_entry_key':digest([e['entity'],e['attribute'],e['scope'],e['context']])} for e in es] for (kind,i),es in new.items() if es}
    assert all(k in {c['id'] for c in cards} for k in sidecar)
    oldready={r['id'] for r in rows if r['offline_group_ready']};newfacts={i for kind,i in new if kind=='facts' and new[kind,i]}
    summary={'scope':'structural audit and bounded visual re-review; not independent verification of all records','counts':dict(Counter(x['kind'] for x in items)),'status_counts':{k:dict(Counter(x['status'] for x in items if x['kind']==k)) for k in ('facts','relationships','table_cells','formulas','constraints')},'flags':{k:dict(Counter(f for x in items if x['kind']==k for f in x['structural_flags'])) for k in ('facts','relationships','table_cells','formulas','constraints')},'legacy_ready_facts':len(oldready),'new_scoped_facts':len(newfacts),'overlap':len(oldready&newfacts),'combined_structured_facts':len(oldready|newfacts),'pending_facts':len(facts)-len(oldready|newfacts),'legacy_ready_groups':inv['ready_groups'],'reviewed_entries':len(v.entries),'reviewed_relationships':len({e['id'] for e in v.entries if e['kind']=='relationships'}),'reviewed_pdf_pages':sorted({p for e in v.entries for p in e['source']['pdf_pages']}),'legacy_typed_source_blocked_reexamined':len({x['id'] for x in rows if x['kind']=='facts' and x['typed_quantity'] and not x['existing_source_gate']}&newfacts),'catalogue_sha256_unchanged':oldhash,'catalogue_count':len(cards),'sidecar_records':len(sidecar),'automatic_answer_authorizations':0,'production_modified':False,'gpu_run':False}
    return items,sidecar,summary
