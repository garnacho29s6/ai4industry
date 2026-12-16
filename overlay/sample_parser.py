"""Official multiline parser v224: deterministic explicit layout + native TII advisory.
No modifications to the pinned FTReady files; legacy formats delegate unchanged.
"""
import re,sys,functools,unicodedata,inspect
from contextvars import ContextVar
from contextlib import contextmanager
_events=ContextVar("sample_parser_events",default=None)

def _event(name,raw):
    events=_events.get()
    if events is not None:events.append((name,raw))
HEADER=re.compile(r"^\s*Câu\s+\d+\s*\.\s*\((Chọn 1 đáp án|Chọn nhiều đáp án|Đúng\s*/\s*sai)\)\s*$",re.I)
OPTION=re.compile(r"^[ \t]*([A-Za-z])[.)：:．][ \t]+(.*)$")
COMPACT_OPTION=re.compile(r"^[ \t]*([A-Fa-f])[.)．]([^\s].*)$")
MALFORMED_OPTION=re.compile(r"^[ \t]*(?:[A-F][.)：:]\s*$|[A-F][)]:?\s+|[A-F][:：]\s+|\([A-F]\)\s+)")
TYPES={'chọn 1 đáp án':('sc','single_choice'),'chọn nhiều đáp án':('ma','multi_answer'),'đúng/sai':('tf','true_false')}

def _split_legacy_sample(raw):
    lines=raw.strip().splitlines()
    match=HEADER.fullmatch(unicodedata.normalize('NFC',lines[0])) if lines else None
    if not match:return None
    kind=TYPES[re.sub(r'\s*/\s*','/',match[1].casefold())]
    stem=[];options={};active=None
    for line in lines[1:]:
        m=OPTION.fullmatch(line) or COMPACT_OPTION.fullmatch(line)
        if m:
            key=m[1].upper();expected=chr(65+len(options))
            if key!=expected or key not in 'ABCDEF':raise ValueError(f'Nhãn {key} không hợp lệ; cần {expected}')
            active=key;options[key]=m[2]
        elif MALFORMED_OPTION.match(line.upper()):raise ValueError('Nhãn phương án rỗng hoặc không đúng dạng A. nội dung')
        elif active is None:stem.append(line)
        else:options[active]+='\n'+line
    stem='\n'.join(stem).strip();options={k:v.strip() for k,v in options.items()}
    if not stem or len(options)<2 or any(not v for v in options.values()):raise ValueError('Thiếu thân câu hoặc phương án')
    return kind,stem,options

# BTC clipboard grammar. Only leading, explicitly recognized metadata is
# removed; no semantic rewriting of questions, options, numbers or units.
# Only short aliases and neutral category labels require a lookup. All
# Vietnamese wording is classified by token composition below.
_BTC_TYPES = {'sc':('sc','single_choice'), 'ma':('ma','multi_answer'),
              'tf':('tf','true_false'), 't/f':('tf','true_false')}
_BTC_HEAD=re.compile(r'^\s*(?:c[âa]u\s+h[ỏo]i|c[âa]u\s+\d+)\s*(?=[:：.\-–—\(\[\{（［【〈<｛《*]|$)',re.I)
_BTC_SEP=re.compile(r'^\s*(?:[đd][áa]p\s+[áa]n|ph[ưu][ơo]ng\s+[áa]n|c[áa]c\s+ph[ưu][ơo]ng\s+[áa]n|c[áa]c\s+[đd][áa]p\s+[áa]n|l[ựu]a\s+ch[ọo]n|options|answers)\s*[:：]\s*(.*)$',re.I)
_BTC_OPT=re.compile(r'^\s*(?:\*\*|__)?(?:([A-Fa-fＡ-Ｆａ-ｆ])[.)：:．、]|\(([A-Fa-fＡ-Ｆａ-ｆ])\)|\[([A-Fa-fＡ-Ｆａ-ｆ])\])(?:\*\*|__)?\s*(.*)$')
_BTC_BRACKETS={'(':')','[':']','{':'}','（':'）','［':'］','【':'】','〈':'〉','<':'>','｛':'｝','《':'》'}
_BTC_PLAIN=re.compile(r'^([^:：\n]{1,120})[:：]\s*')
_BTC_SCOPE=ContextVar('btc_structured_request',default=None)


def _type_name(s):
    # Normalize metadata only, never the question or option text.
    s=unicodedata.normalize('NFKC',s).casefold().replace('đ','d')
    s=s.translate({0x200b:None,0x200c:None,0x200d:None,0xfeff:None})
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c))
    s=re.sub(r'^loai\s+cau\s+hoi\s*[:：]\s*','',s.strip())
    s=re.sub(r'\s*/\s*','/',s)
    s=re.sub(r'[-_–—]',' ',s)
    s=re.sub(r'[?!.:,;]+',' ',s)
    return ' '.join(s.split()).strip(' ?!:.')

_BTC_TYPES={_type_name(k):v for k,v in _BTC_TYPES.items()}
_MCQ=('mcq','mcq')  # generic category, NOT an explicit single-choice constraint
_BTC_TYPES.update({x:_MCQ for x in ('mcq','multiple choice','trac nghiem','chon dap an','chon dap an dung','chon phuong an','chon phuong an dung','chon cau tra loi dung')})
_BTC_CATEGORY=re.compile(r'^\s*(?:\d+\s*[.)、:]\s*)?(?:\*\*|__)?(mcq|t\s*/\s*f|tf|true\s*/\s*false|multiple\s+choice)(?:\*\*|__)?\s*[:：.]?\s*$',re.I)


# Type recognition works only on bounded header metadata, not the question.
_SC=('sc','single_choice');_MA=('ma','multi_answer');_TF=('tf','true_false')
_WORDS=re.compile(r'[a-z]+|[0-9]+')
# Used ONLY to distinguish unmarked metadata from ordinary prose. Explicit
# bracketed/labelled metadata can use new wording without adding dictionary entries.
_META_WORDS=frozenset('loai cau hoi trac nghiem co the duoc phep hay hoac va la chon lua dap an phuong nhieu mot duy nhat chi dung sai tat ca cac tra loi chinh xac phu hop toi da thieu it nhat lon hon tu den so luong bang xac dinh danh gia nhan dinh menh de t f true false single multi multiple answer answers choice choices select selection sc ma tf mcq please answer correct incorrect khong cam not no tich danh dau tick pick muc'.split())
_ANSWER_NOUN=re.compile(r'\b(?:dap an|phuong an|lua chon|cau tra loi|tra loi|answer(?:s)?|choice(?:s)?)\b')
_SELECT_WORD=re.compile(r'\b(?:chon|lua chon|co|duoc|dap an|phuong an|tra loi|answer|select)\b')

def _kind_for(name, *, explicit=False):
    if len(name)>120:return None
    name=_type_name(name)
    words=set(_WORDS.findall(name))
    known=_BTC_TYPES.get(name)
    if known:return known
    if not words or (not explicit and not all(w in _META_WORDS or w.isdecimal() for w in words)):
        return None
    tf=({'dung','sai'}<=words or {'true','false'}<=words)
    multi=('nhieu' in words or 'multiple' in words or 'multi' in words or bool(re.search(r'\btat ca\b',name)) or ('cac' in words and bool(_ANSWER_NOUN.search(name))))
    single=('1' in words or 'mot' in words or 'single' in words or 'duy nhat' in name or ('dung nhat' in name and not (multi or tf)))
    # Do not reinterpret negated or incompatible instructions as an answer type.
    if (tf or multi or single) and re.search(r'\b(?:khong|cam|not|no)\b',name):
        raise ValueError('Nhãn loại câu hỏi có phủ định; cần kiểm tra lại')
    nums={int(w) for w in words if w.isdecimal()}
    if nums and (_ANSWER_NOUN.search(name) or _SELECT_WORD.search(name) or words=={str(n) for n in nums}):
        if nums=={2} and re.search(r'\b(?:it nhat|toi thieu|tu)\s+2\b',name) and not re.search(r'\b(?:toi da|nhieu nhat|den)\b',name):
            multi=True
        elif nums!={1}:
            # Exact/other bounds cannot be safely enforced by all FINAL solvers.
            raise ValueError('Chưa hỗ trợ ràng buộc số lượng đáp án: '+name)
    if multi and re.search(r'\bnhieu hon (?:mot|1)\b',name):single=False
    if sum((tf,multi,single))>1:
        raise ValueError('Các chỉ thị loại câu hỏi mâu thuẫn: '+name)
    if tf:return _TF
    if multi:return _MA
    if single:return _SC
    return None


def _type_like(name):
    name=_type_name(name);words=set(_WORDS.findall(name))
    return bool(_ANSWER_NOUN.search(name) or
                re.match(r'^(?:loai cau hoi|chon|lua chon|duoc chon|co the chon|tich|danh dau|co the tich|duoc phep tich|single|multi|true|false)\b',name) or
                (words and words<=_META_WORDS and words&{'dung','sai','nhieu','mot','tf','sc','ma'}))


def _unformat_prefix(line):
    """Remove Markdown emphasis only around a syntactic leading label."""
    line=line.lstrip()
    for mark in ('**','__'):
        if not line.startswith(mark):continue
        end=line.find(mark,2)
        if end<0:continue
        inner=line[2:end].strip();tail=line[end+2:]
        if (_BTC_HEAD.match(inner) and (inner.endswith((':','：',')',']','}')) or not tail.strip() or tail.lstrip()[:1] in (*_BTC_BRACKETS,':','：'))
                or _BTC_CATEGORY.fullmatch(inner) or _BTC_SEP.fullmatch(inner) or _BTC_SEP.fullmatch(inner+tail)
                or (inner[:1] in _BTC_BRACKETS and inner.endswith(_BTC_BRACKETS[inner[0]]))
                or _kind_for(inner)):
            return inner+tail
    return line


def _btc_prefix(line):
    """Return remainder, explicit types, and whether a BTC header was seen."""
    line=_unformat_prefix(line);kinds=[];seen=False;after_delimiter=False
    for _ in range(8):
        line=_unformat_prefix(line)
        # Unbracketed metadata is recognized only when it has metadata vocabulary.
        bare=None if after_delimiter else re.match(r'^c[âa]u\s+h[ỏo]i\s+([^:：]{1,120})[:：]\s*',line,re.I)
        if bare and bare[1][:1] not in _BTC_BRACKETS:
            kind=_kind_for(bare[1])
            if kind:
                kinds.append(kind);seen=True;line=line[bare.end():].lstrip();continue
            if _type_like(bare[1]) and not re.search(r'[?]',bare[1]):
                raise ValueError('Loại câu hỏi chưa được hỗ trợ: '+bare[1])
        head=None if after_delimiter else _BTC_HEAD.match(line)
        if head:
            seen=True;line=_unformat_prefix(line[head.end():])
            # Before the question delimiter, brackets are explicitly metadata.
            if line[:1] in _BTC_BRACKETS:
                end=line.find(_BTC_BRACKETS[line[0]],1)
                if end!=-1 and line[end+1:].lstrip()[:1] in (':','：'):
                    if any(c in _BTC_BRACKETS for c in line[1:end]):raise ValueError('Nhãn loại câu hỏi lồng ngoặc hoặc thiếu dấu đóng')
                    kind=_kind_for(line[1:end],explicit=True)
                    if not kind:raise ValueError('Loại câu hỏi chưa được hỗ trợ: '+line[1:end])
                    kinds.append(kind);line=line[end+1:].lstrip()[1:].lstrip();after_delimiter=True;continue
            if line[:1] in (':','：','.','-','–','—'):
                after_delimiter=line[:1] in (':','：')
                line=line[1:].lstrip()
            continue
        if line[:1] in _BTC_BRACKETS:
            end=line.find(_BTC_BRACKETS[line[0]],1)
            if end!=-1:
                name=line[1:end]
                if any(c in _BTC_BRACKETS for c in name) and _type_like(name):
                    raise ValueError('Nhãn loại câu hỏi lồng ngoặc hoặc thiếu dấu đóng')
                # Leading brackets may be technical notation: only a type cue
                # makes them metadata, unless a colon explicitly delimits them.
                kind=_kind_for(name,explicit=True) if (_type_like(name) or _kind_for(name) or len(_WORDS.findall(_type_name(name)))==1 and _type_name(name) in ('1','mot','nhieu')) else None
                if kind:
                    kinds.append(kind);seen=True;line=line[end+1:].lstrip()
                    if line[:1] in (':','：'):line=line[1:].lstrip()
                    continue
                if _type_like(name):raise ValueError('Loại câu hỏi chưa được hỗ trợ: '+name)
            elif _type_like(line[1:]) or _kind_for(line[1:]):
                raise ValueError('Thiếu dấu đóng nhãn loại câu hỏi')
        if after_delimiter:break
        category=_BTC_CATEGORY.fullmatch(line)
        if category:
            kinds.append(_kind_for(category[1]));seen=True;line='';break
        exact=_kind_for(line)
        if exact:
            kinds.append(exact);seen=True;line='';break
        typed=re.match(r'^lo[ạa]i\s+c[âa]u\s+h[ỏo]i\s*[:：]\s*(.*)$',line,re.I)
        if typed:
            kind=_kind_for(typed[1],explicit=True)
            if not kind:raise ValueError('Loại câu hỏi chưa được hỗ trợ: '+typed[1])
            kinds.append(kind);seen=True;line='';break
        plain=_BTC_PLAIN.match(line)
        if plain:
            kind=_kind_for(plain[1])
            if kind:
                kinds.append(kind);seen=True;line=line[plain.end():].lstrip();continue
        break
    return line,kinds,seen


def _btc_sep(line):
    line=line.lstrip()
    for mark in ('**','__'):
        if line.startswith(mark):
            end=line.find(mark,2)
            if end>=0:
                m=_BTC_SEP.fullmatch(line[2:end].strip()+line[end+2:])
                if m:return m
    return _BTC_SEP.fullmatch(line)


def split_btc(raw):
    """Deterministic multiline clipboard parser; None delegates legacy inputs."""
    lines=unicodedata.normalize('NFC',raw).lstrip('\ufeff').strip().splitlines()
    if not lines:return None
    if re.match(r'^\s*(?:sc|ma|tf)\s+',lines[0],re.I):return None
    # Preserve original inline binary Quick Mode, not a bare BTC statement.
    if len(lines)==1 and re.fullmatch(r'\s*\[Đúng/Sai\] +.+? +A\. +Đúng +B\. +Sai *',lines[0],re.I):return None
    # Inline legacy Quick Mode is unchanged. A BTC header without options is
    # rejected, not silently reinterpreted as a different question.
    has_opts=any(_BTC_OPT.fullmatch(line) for line in lines[1:])
    has_sep=any(_btc_sep(line) for line in lines[1:])
    first,first_types,head=_btc_prefix(lines[0])
    if not (has_opts or has_sep or head or first_types):return None
    kinds=[]
    for i,line in enumerate(lines):
        if not line.strip():continue
        line,ks=(first,first_types) if i==0 else _btc_prefix(line)[:2];kinds.extend(ks)
        if line.strip():
            lines=[line,*lines[i+1:]];break
    else:raise ValueError('Thiếu nội dung câu hỏi')
    # A second explicit question header/category is a separate question,
    # not continuation text. Reject multi-question clipboard pastes.
    if any(_BTC_HEAD.match(line.lstrip().lstrip("*_")) or _BTC_CATEGORY.fullmatch(line.strip().strip("*_")) for line in lines[1:]):
        raise ValueError('Phát hiện câu hỏi khác; chỉ gửi một câu hỏi')
    # If an explicit answer delimiter exists, all preceding text is the stem,
    # even lines that look like A. Graham Bell or numbered sub-statements.
    separators=[(i,m) for i,line in enumerate(lines) if (m:=_btc_sep(line))]
    if len(separators)>1:raise ValueError('Nhiều dòng Đáp án; chỉ gửi một câu hỏi')
    if separators:
        i,m=separators[0];stem=lines[:i];optlines=[m[1],*lines[i+1:]]
    else:
        i=next((i for i,line in enumerate(lines[1:],1) if _BTC_OPT.fullmatch(line)),len(lines))
        stem=lines[:i];optlines=lines[i:]
    opts={};active=None
    for line in optlines:
        m=_BTC_OPT.fullmatch(line)
        if m:
            key=unicodedata.normalize('NFKC',next(g for g in m.groups()[:3] if g is not None)).upper()
            if key in opts:raise ValueError('Trùng nhãn phương án '+key)
            if key not in 'ABCD':raise ValueError('Format BTC chỉ hỗ trợ nhãn A–D')
            active=key;opts[key]=m[4]
        elif _BTC_HEAD.match(line) or _btc_sep(line):
            raise ValueError('Phát hiện câu hỏi khác; chỉ gửi một câu hỏi')
        elif active is not None:
            opts[active]+='\n'+line
        elif line.strip():raise ValueError('Cần nhãn phương án ngay sau dòng Đáp án')
    explicit=[k for k in kinds if k!=_MCQ]
    if len(set(explicit))>1 or (_MCQ in kinds and ('tf','true_false') in explicit):raise ValueError('Các nhãn loại câu hỏi mâu thuẫn')
    kind=explicit[0] if explicit else ('sc','single_choice')
    stem='\n'.join(stem).strip();opts={k:opts[k].strip() for k in sorted(opts)}
    # BTC T/F supplies only a statement. Materialize the fixed binary
    # domain for the pinned runtime, never a guessed answer.
    if kind[1]=='true_false' and not separators and not optlines and stem:
        opts={'A':'Đúng','B':'Sai'}
    if not stem or not opts or any(not x for x in opts.values()):raise ValueError('Thiếu nội dung câu hỏi hoặc phương án')
    allowed=('AB','ABCD') if kind[1]=='true_false' else ('ABCD',)
    if ''.join(opts) not in allowed:raise ValueError('Thiếu hoặc sai nhãn phương án; cần '+('A–B hoặc A–D' if kind[1]=='true_false' else 'A–D'))
    return kind,stem,opts


def _is_legacy_sample(raw):
    lines=raw.strip().splitlines()
    return bool(lines and HEADER.fullmatch(unicodedata.normalize('NFC',lines[0])) and not any(_btc_sep(x) for x in lines[1:]))


def _split_uncached(raw):
    # Preserve exact old grammar, including its validation rules. A new
    # clipboard separator is the only exception to this precedence.
    return _split_legacy_sample(raw) if _is_legacy_sample(raw) else split_btc(raw)


def split_sample(raw):
    cached=_BTC_SCOPE.get()
    if cached is not None and raw==cached[0]:
        kind,stem,opts=cached[1]
        return kind,stem,dict(opts)
    return _split_uncached(raw)


@contextmanager
def structured_request(raw):
    """Reuse a parsed record for one synchronous request; no cross-question cache."""
    item=_split_uncached(raw)
    if item is None:
        yield None;return
    kind,stem,opts=item
    token=_BTC_SCOPE.set((raw,(kind,stem,tuple(opts.items()))))
    try:yield {'question_type':kind[1],'question':stem,'options':dict(opts)}
    finally:_BTC_SCOPE.reset(token)


def canonical_question(raw):
    """Public minimal structured record, separate from pinned native representation."""
    from canonical_v2253 import canonical
    item=split_sample(raw)
    if item is None:
        from ai4industry.competition import parse_raw
        q,_=parse_raw(raw)
    else:
        kind,stem,opts=item
        q={'question':stem,'question_type':kind[1],'options':opts}
        if not _is_legacy_sample(raw):return q
    return canonical(q,native=item is None)


def wrap(legacy,arity):
    @functools.wraps(legacy)
    def parse(raw,*args,**kwargs):
        item=split_sample(raw)
        if item is None:return legacy(raw,*args,**kwargs)
        if arity==3:_event("detailed",raw)
        (short,kind),stem,opts=item
        # Use native parser to construct its own record/reason/details. The
        # safe temporary template cannot contain misleading option labels.
        token='ZzQstemV222Zz'; markers={k:f'ZzQoption{k}V222Zz' for k in opts}
        template=short+' '+token+'? '+' '.join(f'{k.lower()}, {v}' for k,v in markers.items())
        result=legacy(template,*args,**kwargs)
        if not isinstance(result,tuple) or len(result)!=arity:
            raise RuntimeError(f'Native parser return contract changed: expected {arity} values')
        q=result[0]
        if q.get('question_type')!=kind or q.get('options')!=markers or token not in q.get('question',''):
            raise RuntimeError('Pinned runtime parser template contract changed')
        if any(x in raw for x in [token,*markers.values()]):raise ValueError('Reserved parser marker in input')
        replacements={template:raw,token+'?':stem,token:stem,**{v:opts[k] for k,v in markers.items()}}
        pattern=re.compile('|'.join(re.escape(x) for x in sorted(replacements,key=len,reverse=True)))
        def restore(x):
            if isinstance(x,str):return pattern.sub(lambda m:replacements[m[0]],x)
            if isinstance(x,dict):return {k:restore(v) for k,v in x.items()}
            if isinstance(x,list):return [restore(v) for v in x]
            if isinstance(x,tuple):return tuple(restore(v) for v in x)
            return x
        q=restore(q);q['options']=opts
        # Preserve native metadata shape. Template coordinates, if any, are
        # diagnostics from the native constructor, not original text offsets.
        return (q,*[restore(v) for v in result[1:]])
    parse._sample_v224=True
    return parse


def _replace_aliases(old,new):
    # Handles module-level from-imports; local imports resolve patched module attributes.
    for name,mod in list(sys.modules.items()):
        if mod is not None and (name=='ai4industry' or name.startswith('ai4industry.')):
            for key,val in list(vars(mod).items()):
                if val is old:setattr(mod,key,new)


# Explicit official header is authoritative for type and cardinality. The
# original question is never edited. Scope is request-local and exact-match.
_scope=ContextVar('structured_validation_scope',default=None)

def _scope_match(stem,opts=None):
    item=_scope.get()
    return item if item is not None and isinstance(stem,str) and (opts is None or opts==item[2]) and stemnorm(stem)==stemnorm(item[1]) else None

def header_bounds(item):
    from ai4industry.competition import binary_options
    if item[0][1]=='multi_answer':return (2,len(item[2]))
    if item[0][1]=='true_false' and not binary_options(item[2]):return (None,None)
    return (1,1)

def _install_analysis():
    from ai4industry import competition,engine
    native=competition.analyze_type
    if not getattr(native,'_header_lock_v224',False):
        @functools.wraps(native)
        def analyze(stem,options,default='single_choice'):
            item=_scope_match(stem,options)
            if item is None:return native(stem,options,default)
            kind=item[0][1]
            return kind,'quick_command',1 if header_bounds(item)==(1,1) else None
        analyze._header_lock_v224=True
        _replace_aliases(native,analyze);competition.analyze_type=analyze
    native_bounds=competition.selection_bounds
    if not getattr(native_bounds,'_header_lock_v224',False):
        @functools.wraps(native_bounds)
        def bounds(stem,options,*a,**kw):
            item=_scope_match(stem,options)
            return header_bounds(item) if item is not None else native_bounds(stem,options,*a,**kw)
        bounds._header_lock_v224=True
        _replace_aliases(native_bounds,bounds);competition.selection_bounds=bounds
    # Keep selection_intent's semantic negative/exception signal intact. It is
    # not a cardinality authority; native bounds and type above are locked.
    native_raw=engine.AI4Industry.predict_raw_with_trace
    if not getattr(native_raw,'_header_lock_v224',False):
        @functools.wraps(native_raw)
        def raw_predict(self,raw,*a,**kw):
            item=split_sample(raw)
            if item is None:return native_raw(self,raw,*a,**kw)
            from reliability_v224 import recover_trace,_retry
            token=_scope.set(item);retry_token=_retry.set(False)
            try:
                result=native_raw(self,raw,*a,**kw)
                return recover_trace(result,item,kw.get('output_style','human'))
            finally:_retry.reset(retry_token);_scope.reset(token)
        raw_predict._header_lock_v224=True
        engine.AI4Industry.predict_raw_with_trace=raw_predict

class InputValidationReject(ValueError):pass

def validate_record(q):
    from ai4industry import engine
    try:return engine.validate_question(q)
    except ValueError as exc:
        raise InputValidationReject(str(exc)) from exc


def install():
    from ai4industry import competition,engine,tii_integration
    for attr,arity in (('parse_raw_detailed',3),('parse_raw',2)):
        old=getattr(competition,attr)
        if getattr(old,'_sample_v224',False):continue
        if any(getattr(old,tag,False) for tag in ('_sample_v219','_sample_v220','_sample_v221','_sample_v222','_sample_v223')):
            raise RuntimeError('Fresh Python process required; older parser already installed')
        new=wrap(old,arity)
        _replace_aliases(old,new)
        setattr(competition,attr,new)
    old=tii_integration.parse_with_tii
    if not getattr(old,'_sample_guard_v224',False):
        def make_guard(native):
            @functools.wraps(native)
            def observed(raw,default='single_choice',mode='off',model=None):
                _event('tii',raw)
                item=split_sample(raw)
                if item is None or mode!='guard':
                    # Legacy/Quick Mode and explicit off/shadow are unchanged.
                    return native(raw,default,mode,model)
                # FTReady native shadow performs exactly the same independent TII
                # inspection and agreement calculation as guard, without throwing
                # on disagreement/abstention. Explicit, validated header and
                # line labels are authoritative ONLY for this grammar.
                try:
                    q,reason,details=native(raw,default,'shadow',model)
                except Exception as exc:
                    # Structured grammar is already unambiguous. TII is advisory here.
                    q,reason,details=competition.parse_raw_detailed(raw,default)
                    check_record(q,item)
                    policy={'parser_policy':'structured_tii_unavailable','tii_requested_mode':'guard','tii_effective_mode':'shadow','tii_guard_agreement':None,'structured_layout_verified':True,'tii_error':repr(exc)}
                    _event('policy',policy)
                    return q,reason,{**details,**policy}
                check_record(q,item)
                report=details.get('tii')
                if not isinstance(report,dict) or report.get('base_status')!='accepted' or 'agreement' not in report:
                    policy={'parser_policy':'structured_tii_unavailable','tii_requested_mode':'guard','tii_effective_mode':'shadow','tii_guard_agreement':None,'structured_layout_verified':True,'tii_error':'Unexpected advisory report contract'}
                    _event('policy',policy)
                    return q,reason,{**details,**policy}
                agreement=report['agreement']
                if (report.get('status')=='proposal' and (not isinstance(agreement,bool) or any(k not in report for k in ('boundary_agreement','intent_agreement','bounds_agreement')))) or (report.get('status')!='proposal' and agreement is not None):
                    policy={'parser_policy':'structured_tii_unavailable','tii_requested_mode':'guard','tii_effective_mode':'shadow','tii_guard_agreement':None,'structured_layout_verified':True,'tii_error':'Incomplete advisory comparison'}
                    _event('policy',policy)
                    return q,reason,{**details,**policy}
                decision='structured_tii_agree' if agreement is True else 'structured_tii_advisory'
                policy={'parser_policy':decision,'tii_requested_mode':'guard','tii_effective_mode':'shadow',
                        'tii_guard_agreement':agreement,'structured_layout_verified':True}
                if report.get('status')=='proposal':
                    other=report.get('stem') or ''
                    lines=other.strip().splitlines()
                    if lines and HEADER.fullmatch(lines[0]):other='\n'.join(lines[1:])
                    policy['tii_normalized_boundary_agreement']=stemnorm(other)==stemnorm(item[1]) and report.get('options')==item[2]
                    policy['tii_normalized_agreement']=bool(policy['tii_normalized_boundary_agreement'] and report.get('intent')==item[0][1] and tuple(report.get('bounds') or ())==header_bounds(item))
                _event('policy',policy)
                # Preserve the native report, including actual disagreements.
                return q,reason,{**details,**policy}
            observed._sample_guard_v224=True
            return observed
        new=make_guard(old)
        _replace_aliases(old,new)
        tii_integration.parse_with_tii=new
    _install_analysis()
    return competition.parse_raw


def _observed_call(raw,fn):
    events=[]; token=_events.set(events)
    scope_token=_scope.set(split_sample(raw))
    from reliability_v224 import _retry
    retry_token=_retry.set(False)
    try:result=fn()
    finally:_retry.reset(retry_token);_scope.reset(scope_token);_events.reset(token)
    if ('tii',raw) not in events or ('detailed',raw) not in events:
        raise RuntimeError('Official parser path not executed: '+repr([(name, len(text)) for name,text in events]))
    if isinstance(result,dict):result['type_analysis_repairs']=[v for k,v in events if k=='type_analysis_repair']
    return result


def guard_parse(raw):
    """CPU: execute the production structured/legacy TII policy."""
    from ai4industry import engine,tii_integration
    params=inspect.signature(engine.AI4Industry.predict_raw_with_trace).parameters
    default='single_choice'
    for name in ('default','default_type','default_question_type'):
        if name in params and params[name].default is not inspect.Parameter.empty:
            default=params[name].default;break
    def invoke():return tii_integration.parse_with_tii(raw,default,'guard')
    result=_observed_call(raw,invoke) if split_sample(raw) is not None else invoke()
    if not isinstance(result,tuple) or len(result)!=3:
        raise RuntimeError('TII guard return contract changed')
    return result


def checked_predict(ai,raw,**kwargs):
    """Observe the real engine call; supports local imports and global aliases.
    Do not bypass guard or call the model twice. Legacy input is unchanged.
    """
    def invoke():return ai.predict_raw_with_trace(raw,**kwargs)
    if split_sample(raw) is None:return invoke()
    if kwargs.get('tii_mode')!='guard':raise RuntimeError('Official input requires production TII policy')
    return _observed_call(raw,invoke)


def engine_probe(raw, validate=True, allow_validation_reject=False):
    """Run real FTReady method until model boundary; capture actual q, no inference."""
    from ai4industry.engine import AI4Industry
    class ReachedModel(Exception):pass
    class Capture:
        def predict_with_trace(self,q):
            self.q=q
            if validate:
                try:
                    validated=validate_record(q)
                    from ai4industry.competition import analyze_type,selection_bounds
                    item=split_sample(raw)
                    if validated.get('question_type')!=item[0][1] or validated.get('options')!=item[2] or stemnorm(validated['question'])!=stemnorm(item[1]):raise RuntimeError('Validator changed official input')
                    if analyze_type(validated['question'],validated['options'],item[0][1])[0]!=item[0][1] or selection_bounds(validated['question'],validated['options'])!=header_bounds(item):raise RuntimeError('Header lock not applied to validated input')
                except InputValidationReject as exc:
                    if not allow_validation_reject:raise
                    self.validation_error=str(exc)
            raise ReachedModel()
    capture=Capture();events=[];token=_events.set(events);scope_token=_scope.set(split_sample(raw))
    try:
        try:AI4Industry.predict_raw_with_trace(capture,raw,tii_mode='guard',assist_on_ambiguity=False)
        except ReachedModel:pass
        else:raise RuntimeError('Engine did not reach model boundary')
    finally:_scope.reset(scope_token);_events.reset(token)
    if ('tii',raw) not in events or ('detailed',raw) not in events:
        raise RuntimeError('Actual FTReady engine did not invoke patched parser')
    policy=[v for k,v in events if k=='policy']
    if len(policy)!=1:raise RuntimeError('Structured policy missing or repeated')
    check_record(capture.q,split_sample(raw))
    return capture.q,{**policy[0],'type_analysis_repairs':[v for k,v in events if k=='type_analysis_repair'],'validation_error':getattr(capture,'validation_error',None)}


def stemnorm(s):
    from ai4industry.competition import strip_type_tag
    s=unicodedata.normalize('NFC',strip_type_tag(s)).strip()
    s=re.sub(r'^(?:sc|ma|tf)\s+', '',s,flags=re.I)
    s=re.sub(r'^\[(?:Một đáp án|Nhiều đáp án|Đúng/Sai)\]\s*','',s,flags=re.I)
    return re.sub(r'\s+',' ',s).rstrip(' ?.').strip()


def check_record(q,item):
    (_,kind),stem,opts=item
    if q['question_type']!=kind or q['options']!=opts or stemnorm(q['question'])!=stemnorm(stem):
        raise RuntimeError(f'Parser record mismatch: {q!r}')
    return q


def check_guard(raw):
    item=split_sample(raw)
    if item is None:raise ValueError('Official sample header required for regression gate')
    return check_record(guard_parse(raw)[0],item)


def regression_prompts():
    # Synthetic, not taken from benchmark or its answer keys.
    return (
      'Câu 1. (Chọn 1 đáp án)\nTên giao thức nào có dấu chấm và chữ số?\n\nA. TCP\nB. UDP\nC. X.25',
      'Câu 2. (Chọn 1 đáp án)\nKý hiệu đơn vị dữ liệu giao thức nào chứa PDU?\n\nA. (N)-SDU\nB. (N)-PDU\nC. (N)-PCI\nD. (N)-SAP',
      'Câu 3. (Chọn 1 đáp án)\nTên nào có chữ viết tắt R.W.?\n\nA. R.W. Hamming\nB. A. Graham Bell\nC. C. Shannon\nD. H. Nyquist',
      'Câu 4. (Chọn nhiều đáp án)\nPhương án nào chứa chữ TCP hoặc UDP?\n\nA. TCP\nB. UDP\nC. IP\nD. Bộ nối T. loại khác',
      'Câu 5. (Đúng/sai)\nTCP là giao thức hướng kết nối.\n\nA. Đúng\nB. Sai',
      'Câu 6. (Chọn nhiều đáp án)\nKhi lựa chọn một thiết bị mạng, các thuộc tính nào có thể đo được?\n\nA. Công suất\nB. Khối lượng\nC. Điện áp\nD. Nhiệt độ',
      'Câu 7. (Đúng/sai)\nViệc lựa chọn một thiết bị luôn bảo đảm không có lỗi.\n\nA. Đúng\nB. Sai',
    )


def probe_guard():
    return [engine_probe(raw)[0] for raw in regression_prompts()]
