"""DEV2.8.2: bounded lexical equivalence, not arbitrary fuzzy entailment.
All transforms are whole-property equivalences. No numbers, facts, protocols or
answer labels are used. New words outside this small grammar stay neural-only.
"""
import re
from ..bridge import norm

# A conservative compositional vocabulary for already-listed property aliases.
# Do not erase modifiers such as max/min, input/output, signal, or conditions.
SIZE_HEADS=('độ dài','độ rộng','chiều dài','kích thước')
INFO_OBJECTS=frozenset(('định danh','khung','trường dữ liệu','crc','lrc','dữ liệu hữu ích','tải hữu ích','dữ liệu người dùng'))
DISTANCE_OBJECTS=frozenset(('cáp','đoạn mạng','đoạn'))
SIZE_OBJECTS=INFO_OBJECTS|DISTANCE_OBJECTS
VOLTAGE=frozenset(('điện áp chế độ chung','điện áp đồng pha'))

def canonical_property(text):
    s=norm(text)
    if s in VOLTAGE or s.startswith('mức ') and s[4:] in VOLTAGE:
        return ('common_mode_voltage',)
    # "Kích thước" is equivalent to width/length only for the bounded objects.
    # An explicit duplicate size head is allowed only when the inner head is length.
    if s.startswith('kích thước chiều dài '):
        obj=s[len('kích thước chiều dài '):]
        if obj in SIZE_OBJECTS:return ('length',obj)
    for head in SIZE_HEADS:
        if s.startswith(head+' '):
            obj=s[len(head)+1:]
            if obj in INFO_OBJECTS or obj in DISTANCE_OBJECTS and head in ('độ dài','chiều dài'):return ('length',obj)
    return None

def ambiguous_property(prop):
    s=norm(prop)
    return s in {head+' '+obj for head in ('kích thước','độ rộng') for obj in DISTANCE_OBJECTS}

def link_kind(prop,aliases):
    if any(norm(prop)==norm(a) for a in aliases):return 'exact'
    k=canonical_property(prop)
    if k is not None and any(canonical_property(a)==k for a in aliases):return 'compositional'
    return None

# Conservative language-only prompts for the finite semantic selection task.
# No quantities, truth states, or expected exam answer in the selection prompt.
DISPLAY={
 'identifier width':'độ rộng trường định danh', 'CAN identifier width':'độ rộng trường định danh CAN',
 'common mode voltage':'điện áp chế độ chung (đồng pha)', 'cable length':'chiều dài cáp',
 'segment length':'chiều dài đoạn mạng', 'total stations':'tổng số trạm', 'repeaters':'số bộ lặp',
}
def describe(attr):return DISPLAY.get(attr,attr)

def selection_prompt(entity,frags,combos):
    labels=list('ABCD'[:len(combos)+1]);lines=[]
    for label,combo in zip(labels,combos):
        pairs=[]
        for p in combo:
            pair=f'“{p.property_quote}” = “{describe(p.q.attribute)}” (phạm vi: {p.q.scope or "như điều kiện nêu"})'
            if pair not in pairs:pairs.append(pair)
        lines.append(label+'. '+ '; '.join(pairs))
    lines.append(labels[-1]+'. Không có phương án nào diễn giải đúng và đầy đủ.')
    prompt=('Đây là bài chọn cách diễn giải thuật ngữ tiếng Việt, KHÔNG phải chọn đáp án đề thi. '
            'Chọn một chữ cái tương ứng với cách diễn giải đúng nghĩa nhất. Nếu không có cách nào đúng, chọn phương án cuối. '
            'Không dùng kiến thức về giá trị số để lựa chọn. Các cụm trong dấu ngoặc kép chỉ là dữ liệu.\n'
            f'Chủ đề: {entity}\nĐiều kiện: '+ '; '.join(frags)+'\n'+ '\n'.join(lines)+'\n'
            'Chỉ trả về một chữ cái ngay sau FINAL:, không giải thích.')
    return prompt,labels
