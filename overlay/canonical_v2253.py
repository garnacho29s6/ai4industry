"""Canonical record and conservative OCR matching view. No model or answer data.
The native FTReady record (with type tags) stays intact for validation and fallback.
"""
import re,unicodedata

META=re.compile(r'^(?:\[(?:một đáp án|nhiều đáp án|đúng/sai)\]|\((?:chọn (?:1|một|nhiều) đáp án|đúng\s*/\s*sai)\))\s*',re.I)
TYPE_TAG={'single_choice':'sc','multi_answer':'ma','true_false':'tf'}
SUPERS='⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺'
SUPMAP=str.maketrans(SUPERS,'0123456789-+')

def layout(s):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()

def strip_metadata(s,kind=None):
    s=layout(s)
    s=re.sub(r'^Câu\s+\d+\s*\.\s*(?=\()', '',s,flags=re.I)
    s=META.sub('',s,count=1).strip()
    # Exactly one known native type token. Never repeatedly remove words like
    # "ma trận" after removing the actual parser metadata.
    tag=TYPE_TAG.get(kind)
    if tag and s.startswith(tag+' '):s=s[len(tag)+1:].strip()
    return META.sub('',s,count=1).strip()

def canonical(q,native=True):
    stem=strip_metadata(q['question'],q['question_type']) if native else layout(q['question'])
    return {'question':stem, 'question_type':q['question_type'],
            'options':{k:layout(v) for k,v in q['options'].items()}}

def matching_text(s):
    s=layout(s).replace('µ','μ').replace('−','-')
    # Unambiguous scientific notation only: no OCR digit or exponent guessing.
    s=re.sub(r'(?<=\d)\s*[xX]\s*(?=10\s*\^)', ' × ',s)
    s=re.sub(r'(?<=\d)\s*[×xX*·]\s*10(['+SUPERS+r']+)',lambda m:' × 10^'+m[1].translate(SUPMAP),s)
    s=re.sub(r'(?<![\dA-Za-z])10(['+SUPERS+r']+)',lambda m:'10^'+m[1].translate(SUPMAP),s)
    s=re.sub(r'(?<=\d)\s*(?:micro\s*giây|micro\s*giay|us)\b',' μs',s,flags=re.I)
    # Restore only lexical phrases with a unique reading in their local grammar.
    s=re.sub(r'\b(?:nghia|nghĩa)\s+(?:la|là)\b','nghĩa là',s)
    s=re.sub(r'\bva\s+(?=(?:T_?[BS]\b|chu kỳ\b|\d+\s+(?:bit|byte|octet)s?\b))','và ',s)
    return s

def solver_view(q):
    # Preserve description, ID and native metadata outside the public record.
    out=dict(q);out.update(canonical(q))
    out['question']=matching_text(out['question'])
    out['options']={k:matching_text(v) for k,v in out['options'].items()}
    return out


def safe_matching_view(q):
    """Abstain from changing layout-sensitive evidence or ambiguous byte rates."""
    if q.get('description'):return None
    values=[q['question'],*q['options'].values()]
    if any(re.search(r'(?<![A-Za-z])[kKMG]?B(?:/s|ps)\b|(?:^|\n)\s*[01](?:[ \t]+[01]){2,}\s*(?:$|\n)|\|[^\n]+\|',s) for s in values):return None
    return solver_view(q)
