"""Frozen source-led development cases, distinct compositions and wording.
Not an independent holdout; no answer keys in runtime package.
"""
from test_dev31 import raw,tf
P='Trong CAN cổ điển, CRC Delimiter không thuộc vùng nhồi bit' # scope may be outside compiler
A='Trong khung dữ liệu CAN cổ điển, CRC Delimiter không thuộc vùng nhồi bit'
B='Trong Foundation Fieldbus, LAS không nhất thiết tham gia trao đổi dữ liệu'
C='Theo IEC 61131-5 trong sách, khối WRITE dùng để điều khiển tham số'
D='Trong OPC theo giáo trình, Custom Interfaces dựa trên OLE-Automation'
E='Trong mã NRZ, một dãy bit giống nhau liên tục không làm đổi mức tín hiệu'
F='Trong mạng CAN, tốc độ truyền không cần thống nhất toàn mạng'
G='Trong CAN cổ điển, Data Frame và Remote Frame chỉ có dạng chuẩn'
H='Trong cấu hình bus RS-485 cần trở đầu cuối, phải đặt trở tại mỗi trạm'
DEV=[(tf(A+'; đồng thời '+C),'A'),(tf(B+'; đồng thời '+F),'B'),(tf('('+D+') hoặc ('+E+')'),'A'),(tf('Không đúng rằng ('+A+'; đồng thời '+B+')'),'B'),(tf('('+F+') hoặc ('+G+')'),'B'),(tf('Không đúng rằng ('+C+'; đồng thời '+H+')'),'A'),(raw('Những mệnh đề nào đúng?',[D,A,G,C],'multi_answer'),'BD'),(raw('Những mệnh đề nào sai?',[E,F,H,B],'multi_answer'),'BC'),(raw('Nhận định nào đúng?',[G,F,E,D]),'C'),(raw('Nhận định nào sai?',[A,H,C,E]),'B'),(tf(P),'A'),(tf('Trong Foundation Fieldbus, LAS vẫn có thể điều phối truyền thông mà không trực tiếp tham gia trao đổi dữ liệu.'),'A'),(tf('Giao diện Custom của OPC trong giáo trình xây dựng dựa trên COM thuần túy, không phải OLE-Automation.'),'A'),(tf('Nếu có chuỗi bit liên tiếp giống hệt nhau thì mã NRZ giữ nguyên mức tín hiệu.'),'A'),(tf('CAN cổ điển chỉ cho phép khung dữ liệu dạng mở rộng, không có dạng chuẩn.'),'B'),(tf('Với bus RS-485 cần kết thúc đường truyền, mỗi nút mạng phải lắp trở kết thúc riêng.'),'B')]
BAD=[tf(A+'; đồng thời giao thức chưa xác định'),tf('Không đúng rằng '+A+'; đồng thời '+C),tf('Theo hình 4.2, '+A),tf('Trong CAN FD, CRC Delimiter không thuộc vùng nhồi bit'),tf(B+'; đồng thời '+B),raw('Nhận định nào đúng?',[A,A,C,D]),raw('Nhận định nào đúng?',[A,C,D,F]),raw('Các nhận định nào đúng trong Modbus?',[A,C,D,F]),tf('Trong cấu hình bus RS-485 bất kỳ, phải đặt trở tại mỗi trạm'),tf('Theo IEC 61131-5 trong sách, khối WRITE dùng để điều khiển mọi tham số ở mọi thời điểm'),tf('Trong CAN cổ điển, Data Frame và Remote Frame có cả dạng chuẩn và mở rộng; hoặc '+A+'; đồng thời '+C),tf('Không đúng rằng ( '+A)]
def build_dev():
    return [dict(id=f'dev34-{i+1:02d}',raw=q,answer=g,suite='development16',records=[]) for i,(q,g) in enumerate(DEV)]
