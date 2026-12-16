"""Bounded compositional equivalence; full consumption, no facts or answer labels.
Unsupported compounds/qualifiers stay UNKNOWN. Not a general semantic ontology.
"""
import re
from fullbook.compiler.adaptive_semantic import nk

# Direction of an interface property, not the direction of an arbitrary signal.
DIRECTION = {
    'đầu ra': 'out', 'ngõ ra': 'out', 'phía phát': 'out', 'bên phát': 'out',
    'phía gửi': 'out', 'bên gửi': 'out', 'mạch phát': 'out', 'bộ phát': 'out',
    'đầu vào': 'in', 'ngõ vào': 'in', 'phía thu': 'in', 'bên thu': 'in',
    'phía nhận': 'in', 'bên nhận': 'in', 'phía tiếp nhận': 'in', 'mạch nhận': 'in',
    'mạch thu': 'in', 'bộ thu': 'in', 'bộ nhận': 'in',
}

def signature(phrase):
    s=nk(phrase)
    m=re.fullmatch(r'trở kháng (?:(?:ở|của|tại) )?(.+)',s)
    if m and m[1] in DIRECTION:
        return ('impedance','interface_terminal',DIRECTION[m[1]])
    # An interface common-mode quantity must explicitly name the mode.
    if re.fullmatch(r'(?:(?:mức|giá trị) )?(?:điện áp|hiệu điện thế|điện thế|thế điện|thế) (?:đồng pha|chế độ chung)',s):
        return ('voltage','common_mode')
    if re.fullmatch(r'(?:độ rộng|bề rộng|chiều rộng|độ dài|chiều dài|kích thước) (?:của )?(?:trường )?định danh',s) or re.fullmatch(r'số (?:lượng )?bit (?:của )?(?:trường )?định danh',s):
        return ('bit_width','identifier')
    if re.fullmatch(r'(?:độ dài|chiều dài) (?:của )?(?:(?:đường|tuyến|sợi) )?cáp',s):
        return ('length','whole_cable')
    if re.fullmatch(r'(?:độ dài|chiều dài) (?:của )?(?:phân đoạn mạng|đoạn mạng|đoạn)',s):
        return ('length','network_segment')
    return None

# Explicit typed attribute IDs, deliberately not merged with table columns
# that happen to have the same display name (e.g. V_CM vs V_OC).
ATTRIBUTES = {
    'Trở kháng đầu ra': ('impedance','interface_terminal','out'),
    'Trở kháng đầu vào': ('impedance','interface_terminal','in'),
    'common mode voltage': ('voltage','common_mode'),
    'identifier width': ('bit_width','identifier'),
    'cable length': ('length','whole_cable'),
    'segment length': ('length','network_segment'),
}

def verify_link(phrase, eligible):
    sig=signature(phrase)
    # Must be unique across the original scoped, unit-compatible plans.
    matches=sorted(a for a in eligible if sig is not None and ATTRIBUTES.get(a)==sig)
    return {'signature':list(sig) if sig else None,'matches':matches,
            'accepted':matches[0] if len(matches)==1 else None,
            'state':'verified' if len(matches)==1 else 'unknown'}
