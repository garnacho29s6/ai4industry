"""Source-led DEV challenge, NOT independent or FreshHoldout. Frozen before GPU.
Expected answers are test-only and never sent to either encoder.
"""
from test_dev31 import raw,tf

A='Trong CAN cổ điển, Remote Frame được sử dụng để yêu cầu dữ liệu'
B='Trong Foundation Fieldbus, Basic Device có thể trở thành LAS'
C='Cơ chế xử lý lỗi CAN phân biệt nhiễu tạm thời và lỗi lâu dài'
D='Trong OPC theo giáo trình, Automation Interface dựa vào OLE-Automation'
E='Mã NRZ lưỡng cực loại bỏ thành phần dòng một chiều'
F='Theo IEC 61131-5 trong sách, khối READ được dùng để đọc giá trị biến theo thăm dò tuần tự'
G='Trong mạng CAN, tốc độ truyền dẫn phải thống nhất và cố định toàn mạng'
H='Trong token passing, trạm mới phải được thêm vào vòng logic để nhận token'
I='Bit chẵn lẻ một chiều phát hiện chắc chắn ba bit bị lật'
J='Trong CAN cổ điển, Remote Frame không được sử dụng để yêu cầu dữ liệu'
K='Trong cấu hình bus RS-485 cần điện trở đầu cuối, đặt trở ở hai đầu dây chứ không đặt tại mỗi trạm'
L='Theo giáo trình, CAN không đặc tả các dịch vụ thuộc lớp ứng dụng'
M='Với cơ chế chủ/tớ một master không dự phòng, khi trạm chủ hỏng toàn hệ thống truyền thông ngừng hoạt động'
N='Trong OPC theo giáo trình, Custom Interfaces dựa vào COM thuần túy'
O='Trong OPC theo giáo trình, Custom Interfaces dựa vào OLE-Automation'
P='Bit chẵn lẻ một chiều không phát hiện chắc chắn một bit bị lật'
Q='Trong mạng CAN, tốc độ truyền dẫn không cần thống nhất toàn mạng'
R='Trong mô hình OPC COM theo sách, OPC Group chứa các OPC Item'
# Positive and negative propositions, compositions, choices.
CASES=[(tf(x),g) for x,g in [(A,'A'),(B,'B'),(C,'A'),(D,'A'),(E,'B'),(F,'A'),(G,'A'),(H,'A'),(I,'A'),(J,'B'),(K,'A'),(L,'A'),(M,'A'),(N,'A'),(O,'B'),(P,'B'),(Q,'B'),(R,'A')]]
CASES += [(tf(A+'; đồng thời '+B),'B'),(tf('('+C+') hoặc ('+E+')'),'A'),(tf('Không đúng rằng ('+A+'; đồng thời '+D+')'),'B'),(tf('Không đúng rằng không đúng rằng '+I),'A'),(raw('Những mệnh đề nào đúng?',[A,B,C,E],'multi_answer'),'AC'),(raw('Các nhận định nào sai?',[D,E,F,J],'multi_answer'),'BD'),(raw('Nhận định nào đúng?',[B,E,G,J]),'C'),(raw('Nhận định nào sai?',[H,I,O,M]),'C')]
BAD=[tf(x) for x in [A.replace('CAN cổ điển','CAN FD'),A.replace('yêu cầu dữ liệu','gửi dữ liệu'),B.replace('Basic Device','mọi thiết bị'),C.replace('lỗi lâu dài','mọi lỗi'),G.replace('phải','có thể'),H.replace('phải','có thể'),I.replace('ba','bốn'),K.replace('cần điện trở đầu cuối','bất kỳ'),M.replace('không dự phòng','có dự phòng'),F.replace('đọc giá trị biến','ghi giá trị biến'),N.replace('COM thuần túy','COM hoặc DCOM'),A+'; đồng thời giao thức không rõ',A+'; hoặc một khẳng định không có bằng chứng','Không đúng rằng '+A+'; đồng thời '+C,A+'; đồng thời '+A,A+'; đồng thời '+C+'; hoặc '+E,'Trong hình 4.2, '+A]]
BAD += [raw('Các nhận định nào đúng?',[A,A.replace('được sử dụng để','được dùng để'),B,E],'multi_answer'),raw('Nhận định nào đúng trong Ethernet?',[A,B,C,E]),raw('Nhận định nào đúng?',[A,C,B,E])]
# Deliberately freer, still source-led, not used to add equivalence rules.
# Report abstentions as misses; unlike BAD, these have a determinate answer.
FREE=[(tf(s),g) for s,g in [
 ('Một trạm CAN cổ điển muốn nhận dữ liệu thì có thể phát khung yêu cầu Remote Frame.','A'),
 ('Ở Foundation Fieldbus, thiết bị Basic Device có quyền đảm nhiệm vai trò điều phối LAS.','B'),
 ('CAN có cơ chế phân biệt giữa lỗi chỉ xảy ra thoáng qua và lỗi tồn tại lâu.','A'),
 ('Giao diện Automation trong OPC theo giáo trình được xây dựng trên cơ sở OLE-Automation.','A'),
 ('Thành phần một chiều của tín hiệu NRZ lưỡng cực bị khử hoàn toàn.','B'),
 ('Theo mô hình IEC 61131-5 trong sách, việc hỏi lần lượt để lấy giá trị biến được thực hiện qua khối READ.','A'),
 ('Các nút thuộc cùng mạng CAN được phép lựa chọn tốc độ truyền khác nhau.','B'),
 ('Một nút mới muốn nhận token thì trước hết phải tham gia mạch vòng logic của cơ chế token passing.','A'),
 ('Nếu đúng ba bit bị đảo, phương pháp chẵn lẻ một chiều không thể nhận biết lỗi đó.','B'),
 ('Với bus RS-485 cần kết thúc đường truyền, mỗi trạm đều phải gắn một điện trở kết thúc.','B'),
 ('Trong OPC theo sách, các đối tượng OPC Item được tổ chức bên trong một OPC Group.','A'),
 ('Hệ chủ/tớ chỉ có một master và không có dự phòng vẫn tiếp tục truyền thông bình thường khi master hỏng.','B'),
]]
# Topic-level target annotations for the 12 free paraphrases; kept in evaluator,
# never included in worker input. Does not imply equivalence or correct polarity.
FREE_ATOMS=['r023','r042b','r028','r056b','r012','r052','r024','r008a','r009c','r016','r055','r002b']
