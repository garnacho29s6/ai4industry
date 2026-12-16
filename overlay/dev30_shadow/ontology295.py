"""Full-consumption language grammar and source-indexed typed attribute catalogue.
No source values or answer keys participate in linking. Explicit qualifiers are
preserved; unknown properties are never upgraded by fuzzy similarity.
"""
import re
from collections import defaultdict, Counter
from fullbook.compiler import adaptive_semantic as base
from fullbook.compiler.universal_knowledge import eligible
from fullbook.compiler.semantic_linking import link_kind, ambiguous_property
from .ontology import signature as prior_signature, ATTRIBUTES as PRIOR

# Attribute IDs are taken verbatim from the reviewed KB. Table-specific rows
# are deliberately separate from receiver range records; no same-unit merging.
TYPES={**PRIOR,
 'CAN identifier width':('bit_width','identifier_can'),
 'Dòng ra ngắn mạch':('current','interface_terminal','out','short_circuit'),
 'Ngưỡng cho giá trị logic 0':('voltage','logic_threshold','0'),
 'Trở kháng đầu ra khi cắt nguồn':('impedance','interface_terminal','out','power_off'),
 'Điện áp đầu ra hở mạch':('voltage','interface_terminal','out','open_circuit'),
 'Điện áp đầu ra khi có tải':('voltage','interface_terminal','out','loaded'),
 'Điện áp chế độ chung $V_{CM}$':('voltage','table_vcm'),
 'Điện áp chế độ chung đầu ra $V_{OC}$':('voltage','table_voc'),
 'distance between devices':('length','device_separation'),
 'L2 payload':('bit_width','l2_payload'),
 'interframe gap':('time_ratio','gap','interframe'),
 'intraframe gap':('time_ratio','gap','intraframe'),
 'repeaters':('count','repeater'),
 'station count':('count','station'),
 'total stations':('count','station','whole_network'),
 'stations per segment':('count','station','per_segment'),
 'termination count':('count','termination_resistor'),
 'termination resistance':('resistance','termination_resistor'),
 'total unit load':('load','receiver','total'),
}
DIMENSIONS={'bit_width':'information','current':'current','voltage':'voltage','impedance':'resistance','resistance':'resistance','length':'distance','time_ratio':'ratio','count':'count','load':'load'}
# Grammar combines property head, object, and required modifier, not arbitrary
# removal of tokens. All patterns consume the whole phrase. Multiple matches
# with different signatures are ambiguous.
V=r'(?:điện áp|hiệu điện thế|điện thế)';OUT=r'(?:đầu ra|ngõ ra)';AT=r'(?:(?:ở|tại|của) )?';PFX=r'(?:(?:mức|giá trị|trị số) )?';CNT=r'số (?:lượng )?';SIZE=r'(?:độ dài|chiều dài|độ rộng|bề rộng|chiều rộng|kích thước)';R=r'điện trở (?:kết thúc|đầu cuối)'
RULES=(
 (PFX+V+' '+AT+OUT+r' (?:(?:khi|lúc) )?hở mạch',TYPES['Điện áp đầu ra hở mạch']),
 (PFX+V+' '+AT+OUT+r' (?:(?:khi|lúc) )?có tải',TYPES['Điện áp đầu ra khi có tải']),
 (r'(?:cường độ )?dòng (?:điện )?'+OUT+r' (?:(?:khi|lúc) )?ngắn mạch',TYPES['Dòng ra ngắn mạch']),
 (r'trở kháng '+AT+OUT+r' (?:khi|lúc) (?:cắt|ngắt) nguồn',TYPES['Trở kháng đầu ra khi cắt nguồn']),
 (r'(?:mức )?ngưỡng (?:ứng với|cho giá trị|của mức) logic 0',TYPES['Ngưỡng cho giá trị logic 0']),
 (r'(?:tổng tải (?:đơn vị|đầu thu)|tổng số (?:đơn vị tải|tải đơn vị))',TYPES['total unit load']),
 (PFX+R,TYPES['termination resistance']),
 (CNT+R,TYPES['termination count']),
 (CNT+r'(?:các )?bộ lặp',TYPES['repeaters']),
 (CNT+r'(?:các )?trạm',TYPES['station count']),
 (r'tổng '+CNT+r'(?:các )?trạm',TYPES['total stations']),
 (CNT+r'trạm (?:trên |trong )?(?:mỗi|một) đoạn(?: mạng)?',TYPES['stations per segment']),
 (r'(?:khoảng cách|cự ly) giữa (?:các |hai )?thiết bị',TYPES['distance between devices']),
 (SIZE+r' (?:của )?(?:dữ liệu|tải hữu ích) lớp 2',TYPES['L2 payload']),
 (SIZE+r' (?:của )?(?:trường )?định danh can',TYPES['CAN identifier width']),
 (r'số (?:lượng )?bit (?:của )?(?:trường )?định danh can',TYPES['CAN identifier width']),
 (r'(?:khoảng lặng|khoảng nghỉ|khoảng thời gian im lặng) giữa (?:hai |các )?khung',TYPES['interframe gap']),
 (r'(?:khoảng lặng|khoảng nghỉ|khoảng thời gian im lặng) (?:ở )?(?:bên )?trong khung',TYPES['intraframe gap']),
)
COMPILED=tuple((re.compile(p),s) for p,s in RULES)

def signatures(phrase):
    s=base.nk(phrase)
    result={sig for p,sig in COMPILED if p.fullmatch(s)}
    old=prior_signature(phrase)
    if old:result.add(old)
    return frozenset(result)

def compatible(signature,attr):
    # CAN qualifier can only be dropped where the entity-specific attribute is
    # explicitly the CAN identifier; the other direction requires explicit CAN.
    target=TYPES.get(attr)
    return signature==target or signature==('bit_width','identifier') and target==('bit_width','identifier_can')

class Catalogue:
    def __init__(self,kb):
        self.kb=kb;self.by_entity=defaultdict(list)
        for entity,attr,scope in sorted(kb.properties,key=lambda k:tuple(str(x) for x in k)):
            self.by_entity[entity].append((entity,attr,scope))
    def link(self,entity,phrase):
        if not isinstance(phrase,str) or not 0<len(phrase)<=180 or ambiguous_property(phrase):return [],'invalid or ambiguous property'
        sigs=signatures(phrase)
        if len(sigs)>1:return [],'ambiguous typed signature'
        hits={}
        for _,attr,_ in self.by_entity.get(entity,()):
            if attr not in TYPES:continue
            alias=link_kind(phrase,base.aliases(attr))
            typed=any(compatible(s,attr) for s in sigs)
            # Do not resolve explicit contradictory qualifiers through an alias.
            if sigs and alias and not typed:continue
            if typed or alias:hits[attr]='typed' if typed else alias
        return sorted(hits.items()),None if hits else 'unrecognized typed attribute'
    def inventory(self,binding):
        rows=[]
        for keys in self.by_entity.values():
            for k in keys:
                entity,attr,scope=k;rs=self.kb.properties[k]
                typed=[r for r in rs if r.quantity is not None]
                good=[r for r in typed if eligible(r,binding)]
                dims={r.quantity[0].semantic if r.relation=='range' else r.quantity.semantic for r in typed}
                reasons=[]
                if attr not in TYPES:reasons.append('unmapped_attribute')
                if not typed:reasons.append('no_typed_quantity')
                if len(typed)!=len(rs):reasons.append('incomplete_typed_group')
                if len(good)!=len(typed):reasons.append('unbound_or_unreviewed')
                if len(dims)!=1 or (attr in TYPES and dims!={DIMENSIONS[TYPES[attr][0]]}):reasons.append('dimension_mismatch')
                if any(r.exceptions for r in rs):reasons.append('exceptions_present')
                if len({(r.conditions,r.exceptions) for r in rs})!=1:reasons.append('different_conditions')
                rows.append(dict(entity=entity,attribute=attr,scope=scope,record_ids=[r.id for r in rs],typed_count=len(typed),eligible_typed_count=len(good),dimensions=sorted(dims),signature=TYPES.get(attr),proof_group_ready=not reasons,reasons=reasons))
        return {'groups':len(rows),'attributes':len({r['attribute'] for r in rows}),'typed_records':sum(r['typed_count'] for r in rows),'eligible_typed_records':sum(r['eligible_typed_count'] for r in rows),'mapped_attributes':len({r['attribute'] for r in rows if r['signature']}),'ready_groups':sum(r['proof_group_ready'] for r in rows),'ready_attributes':len({r['attribute'] for r in rows if r['proof_group_ready']}),'ready_records':sum(len(r['record_ids']) for r in rows if r['proof_group_ready']),'ready_entities':sorted({r['entity'] for r in rows if r['proof_group_ready']}),'block_reasons':dict(Counter(v for r in rows for v in r['reasons'])),'rows':rows,'automatic_answer_allowed':False,'scope':'offline reviewed KB inventory; not runtime coverage'}
