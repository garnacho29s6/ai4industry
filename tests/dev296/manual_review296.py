"""Targeted visual re-review of scanned source; no authorization changes.
The source PDF matches the pinned FullBook SHA. Pages are physical PDF pages.
"""
from pathlib import Path
import hashlib
from fullbook.bridge import BASE
from fullbook.compiler.contract import records
from audit296 import digest
PAGE_HASH={108:'e1f10f71dfbac5f0aa0200ca499d63dabab7227009fbb32af12aadf91844bd06',189:'0ee91e1e6978767fd146005faf261b920b75a898c8923cf264d86d103ca9f10d',210:'b4739979d38a19224cfc62dfc084e66aa1b60b50918e7c4d78d1770d5c28ffa8',211:'4a78f0ad31cc360443f137c2ea0df758ca1b0d123179feb36274c5a1009e03b6'}
REVIEWS={
 'rs485_ul':([108],'supported_contextual','32 tải đơn vị; không đồng nhất với 32 thiết bị. Bản ghi trùng khái niệm với total unit load; cần xử lý alias và scope trước khi nâng cấp.'),
 'rs485_term':([108],'supported_example_only','Ví dụ hai điện trở 120 Ω ở hai đầu mắc song song; không diễn giải 120 Ω là trị số duy nhất.'),
 'devnet_stations':([189],'supported_contextual','Tối đa 64 trạm trên một mạng; MAC-ID từ 0 đến 63. Cần kiểu count riêng, không coi station là SI unit.'),
 'devnet_branch':([189],'supported_strict_bound','Chiều dài đường nhánh dưới 6 m; giữ bất đẳng thức nghiêm ngặt, không biến thành tối đa đạt được.'),
 'interbus_rate':([210,211],'supported_contextual','500 kbit/s là ngữ cảnh thông số cáp đôi dây xoắn; không khẳng định mọi phương tiện truyền đều dùng tốc độ này.'),
 'interbus_distance':([210,211],'supported_contextual','400 m giữa hai thiết bị, ở 500 kbit/s với cáp đôi dây xoắn. Hình 4.21 cũng có các giới hạn khác của bus ngoại vi và bus lắp đặt.'),
 'interbus_total':([210,211],'scope_repair_required','13 km tổng chiều dài nhờ lặp tín hiệu tại từng thiết bị. Bổ sung ngữ cảnh đoạn văn về 500 kbit/s/cáp đôi dây xoắn; không nâng cấp tự động.'),
 'interbus_nodes':([211],'supported_contextual','Tổng số trạm hạn chế 256 trong mô tả giáo trình. Cần chuẩn hóa count và phân biệt số trạm trên mạng với trên đoạn.'),
}
def review():
    for p,h in PAGE_HASH.items():
        if hashlib.sha256((BASE/'evidence_pages'/f'pdf_{p}.png').read_bytes()).hexdigest()!=h:raise ValueError('review page identity')
    rows=records('facts');out=[]
    for i,(pages,verdict,note) in REVIEWS.items():
        r=rows[i];assert set(pages)<=set(r['source']['pdf_pages']);out.append(dict(id=i,review_verdict=verdict,pdf_pages=pages,page_sha256={str(p):PAGE_HASH[p] for p in pages},record_sha256=digest(r),note=note,existing_gate_unchanged=True,automatic_answer_allowed=False))
    return out
