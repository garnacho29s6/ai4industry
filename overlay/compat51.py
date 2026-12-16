"""Format-only planner view. Native guard/validator are authoritative. No gold or benchmark IDs."""
import copy,re
from canonical_v2253 import layout
from sample_parser import split_sample,guard_parse,validate_record
from canonical_v2253 import canonical
LABELS={'single_choice':'Chọn 1 đáp án','multi_answer':'Chọn nhiều đáp án','true_false':'Đúng/sai'}

# An explicit legacy binary label plus exactly two literal terminal choices is
# as unambiguous as the multiline header. No gold, semantic substitutions or
# guessed polarity. The actual structured native guard is still required by
# each serving gate; original output formatting is checked separately.
_BINARY=re.compile(r'^\s*\[Đúng/Sai\] +(.+?) +A\. +(Đúng) +B\. +(Sai) *$',re.I)
_EXTRA_LABEL=re.compile(r'(?<!\w)[A-Fa-f][.)：:] +')

def legacy_parse(raw):
    from ai4industry.competition import parse_raw
    return parse_raw(raw)[0]

def binary_view(raw, parse_legacy):
    m=_BINARY.fullmatch(raw)
    if not m:return None
    stem=m[1];opts={'A':m[2],'B':m[3]}
    if any(x in raw for x in ('\n','\r','\t','|')) or _EXTRA_LABEL.search(stem) or not stem.strip():return None,None,'binary_layout'
    try:
        q=parse_legacy(raw)
        if not isinstance(q,dict) or any(q.get(k) for k in ('description','image','images','image_assets')):return None,None,'binary_external_evidence'
        c=canonical(q)
        # Native parser may normalize terminal sentence punctuation. Never edit
        # the submitted statement; use the independently delimited raw stem.
        if c['question_type']!='true_false' or c['options']!=opts or c['question'].rstrip(' ?. ' )!=layout(stem).rstrip(' ?. '):return None,None,'binary_native_mismatch'
        if {k:v.casefold() for k,v in opts.items()}!={'A':'đúng','B':'sai'}:return None,None,'binary_labels'
        view='Câu 1. (Đúng/sai)\n'+stem+'\nA. '+opts['A']+'\nB. '+opts['B']
        item=split_sample(view)
        if item is None or item[0][1]!='true_false' or item[1]!=stem or item[2]!=opts:return None,None,'binary_roundtrip'
        return view,q,'normalized_explicit_binary'
    except Exception as e:return None,None,'binary_native_reject:'+type(e).__name__

def make_view(raw, parse=guard_parse, validate=validate_record, bounds=None, analyze=None, parse_legacy=legacy_parse):
    if type(raw) is not str or not 0<len(raw)<=3000:return None,None,'length'
    try:
        if split_sample(raw):return raw,None,'explicit'
        if any(x in raw for x in ('ZzQstemV222Zz','ZzQoption')):return None,None,'reserved'
        binary=binary_view(raw,parse_legacy)
        if binary is not None:return binary
        q,_,_=parse(raw)
        if not isinstance(q,dict) or q.get('description') or q.get('image') or q.get('images') or q.get('image_assets'):return None,None,'external_evidence'
        v=validate(copy.deepcopy(q))
        if not isinstance(v,dict) or v.get('description') or v.get('image') or v.get('images') or v.get('image_assets'):return None,None,'external_evidence'
        c=canonical(q);d=canonical(v)
        if c!=d or c['question_type'] not in LABELS:return None,None,'validator_changed'
        kind=c['question_type'];opts=c['options']
        if list(opts)!=list('AB' if kind=='true_false' else 'ABCD'):return None,None,'labels'
        if kind=='true_false' and {k:s.casefold() for k,s in opts.items()}!={'A':'đúng','B':'sai'}:return None,None,'binary_labels'
        # No transformation of line-sensitive values, tables, or missing evidence.
        fields=[q['question'],*q['options'].values(),v['question'],*v['options'].values()]
        if any('\n' in s or '\r' in s or '\t' in s or '|' in s for s in fields):return None,None,'layout_sensitive'
        if not c['question'] or any(not x for x in opts.values()) or len(set(x.casefold() for x in opts.values()))!=len(opts):return None,None,'empty_or_duplicate'
        view='Câu 1. ('+LABELS[kind]+')\n'+c['question']+'\n'+'\n'.join(k+'. '+s for k,s in opts.items())
        item=split_sample(view)
        if not item or item[0][1]!=kind or item[1]!=c['question'] or item[2]!=opts:return None,None,'roundtrip'
        if bounds is None or analyze is None:
            from ai4industry.competition import selection_bounds,analyze_type
            bounds=bounds or selection_bounds;analyze=analyze or analyze_type
        if analyze(v['question'],v['options'],kind)[0]!=kind or tuple(bounds(v['question'],v['options']))!=( (2,len(opts)) if kind=='multi_answer' else (1,1) ):return None,None,'native_intent_or_bounds'
        return view,v,'normalized'
    except Exception as e:return None,None,'native_reject:'+type(e).__name__

def original_output_ok(r,q):
    if q is None:return True
    from ai4industry.scoring import parse
    from ai4industry.competition import format_answer
    label=r['canonical_answer']
    return parse(label,q) is not None and format_answer(label,q,'human')==r['answer']
