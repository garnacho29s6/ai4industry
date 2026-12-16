"""Conservative textbook taxonomy; no evaluation IDs, question/answer cache.
Scope: chapter 1.3 examples of fieldbus and sensor/actuator bus, union only.
Unknown names, qualifications, negations and non-list options abstain.
"""
import re,unicodedata

def norm(s):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s).casefold().replace('–','-').replace('−','-')).strip()
SOURCE='Data-AI4I-Hackathon.pdf'
FIELD=frozenset(norm(s) for s in ('PROFIBUS','ControlNet','INTERBUS','CAN','WorldFIP','P-NET','Modbus','Foundation Fieldbus'))
SENSOR=frozenset(norm(s) for s in ('DeviceNet','AS-i','EIB','Bitbus'))
# Named technologies/protocols in enterprise/company network discussion, not
# fieldbus systems in the chapter's taxonomy. Do not infer negatives from absence.
OTHER=frozenset(norm(s) for s in ('FDDI','ATM','IPX/SPX'))
UNION=r'(?:nhóm )?bus trường (?:hoặc|hay) bus (?:cảm biến\s*/\s*chấp hành|chấp hành\s*/\s*cảm biến)'
PATTERNS=tuple(re.compile(s) for s in (
    r'(?:(?:theo|trong) (?:giáo trình|mục 1\.3),? )?(?:những|các) (?:hệ thống|giao thức|mạng) nào(?: sau đây)? thuộc '+UNION+r'(?: (?:được sử dụng rộng rãi|tiêu biểu))?\??',
    r'(?:(?:theo|trong) (?:giáo trình|mục 1\.3),? )?chọn (?:các|những) (?:hệ thống|giao thức|mạng)(?: sau đây)? thuộc '+UNION+r'\.?',
))
def candidate(q):
    if q.get('question_type')!='multi_answer' or q.get('description'):return {'status':'unsupported'}
    opts=q.get('options',{})
    if not 2<=len(opts)<=6 or list(opts)!=list('ABCDEF'[:len(opts)]):return {'status':'unsupported'}
    s=norm(q['question'])
    # Only parse metadata at the very start, not body words.
    # Normalize leading question metadata only.
    s=re.sub(r'^câu\s+\d+[.:)]\s*','',s)
    prefix=r'^(?:ma\b|\(chọn nhiều đáp án\)|\[nhiều đáp án\])\s*'
    while True:
        cleaned=re.sub(prefix,'',s).strip()
        if cleaned==s:
            break
        s=cleaned
    if not any(p.fullmatch(s) for p in PATTERNS):return {'status':'unsupported'}
    checks=[];selected=[];seen=set()
    for label,raw in opts.items():
        names=[norm(x) for x in re.split(r'[,;]|\s+và\s+',norm(raw).rstrip('.'))]
        if not names or len(set(names))!=len(names) or any(x not in FIELD|SENSOR|OTHER for x in names):return {'status':'unsupported'}
        key=frozenset(names)
        if key in seen:return {'status':'unsupported'}
        seen.add(key)
        verdict=all(x in FIELD|SENSOR for x in names)
        if verdict:selected.append(label)
        checks.append({'option':label,'members':[{'name':x,'group':'fieldbus' if x in FIELD else 'sensor_actuator_bus' if x in SENSOR else 'other_network_technology','source':{'file':SOURCE,'section':'1.3','pdf_page':23 if x in OTHER else 21,'printed_page':8 if x in OTHER else 6}} for x in names],'all_members_in_union':verdict})
    if not 2<=len(selected)<len(opts):return {'status':'unsupported'}
    # The native scoring gate will still validate selection count and labels.
    return {'status':'solved','answer':','.join(selected),'rule':'textbook_fieldbus_union_v225','derivation':checks}
