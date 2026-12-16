"""Conservative Vietnamese surface forms for the reviewed DEV299 manifest.
No record IDs, numeric answers or option-derived scope resolution in this mapping.
Table context includes printed-only policy, not universal standard claims.
"""
from .compiler298 import norm
TABLES={'3.2':('printed table_b00709',['Bảng 3.2; do not infer empty or merged cells; historical textbook']), '4.10':('printed table_b01441',['specific row as printed; do not generalize to other protocols']), '4.11':('printed table_b01492',['specific row as printed; do not generalize to other protocols'])}
# key: canonical attribute, value: exact complete Vietnamese phrases.
ATTR={
 'Đường kính trong':'đường kính trong|đường kính lõi', 'Đường kính ngoài':'đường kính ngoài', 'Độ suy giảm 1 dB/100 m ở tần số':'tần số ứng với độ suy giảm 1 dB/100 m',
 'Loại cáp':'loại cáp', 'Chiều dài đoạn tối đa':'chiều dài đoạn tối đa|chiều dài tối đa của đoạn mạng', 'Số trạm tối đa/đoạn':'số trạm tối đa mỗi đoạn|số trạm tối đa trên một đoạn',
 'termination example':'điện trở kết thúc trong ví dụ', 'master call':'độ dài lời gọi trạm chủ|số bit lời gọi trạm chủ', 'slave reply':'độ dài lời đáp trạm tớ|số bit lời đáp trạm tớ',
 'LRC length':'độ dài LRC|số bit LRC','CRC length':'độ dài CRC|số bit CRC','minimum MAC frame':'độ dài khung MAC tối thiểu','data+PAD':'độ dài dữ liệu cộng PAD',
 'bit rate':'tốc độ bit|tốc độ truyền bit','power source count':'số nguồn cấp|số bộ nguồn','base station current':'dòng tiêu hao cơ sở mỗi trạm','stations per segment':'số trạm mỗi đoạn','total stations':'tổng số trạm','repeaters':'số bộ lặp','reserve current':'dòng dự phòng FDE',
 'data field length':'độ dài trường dữ liệu|số byte trường dữ liệu','MAC ID':'mã MAC ID|địa chỉ MAC ID','address':'giá trị trường địa chỉ|mã trường địa chỉ','LRC width':'độ rộng LRC|số bit LRC','ASCII characters per byte':'số ký tự ASCII trên mỗi byte','CRC width':'độ rộng CRC|số bit CRC','CRC byte order':'thứ tự byte CRC',
 'frame length':'độ dài khung|số bit của khung','reply gap':'khoảng nghỉ từ lời gọi đến lời đáp','user data length':'độ dài dữ liệu người dùng','payload length':'độ dài tải hữu ích','data plus PAD length':'độ dài dữ liệu cộng PAD','minimum frame length':'độ dài khung MAC tối thiểu','backoff slots':'số khe chờ ngẫu nhiên',
}
# Scope phrase and explicit conditions are a single full-consumption grammar production.
# No implicit defaults for missing qualifiers. Modes describe the intended question semantics.
SCOPED=[
 ('RS-485','ví dụ điện trở kết thúc tại hai đầu vật lý mắc song song','individual textbook observation',['each physical end; 2 in parallel'],'example'),
 ('AS-i','lời gọi riêng lẻ của trạm chủ không phải cả chu kỳ','individual textbook observation',['call not cycle'],'exact'),
 ('AS-i','lời đáp riêng lẻ của trạm tớ không phải cả chu kỳ','individual textbook observation',['reply not cycle'],'exact'),
 ('Modbus ASCII','LRC biểu diễn bằng hai ký tự ASCII hex','individual textbook observation',['two ASCII hex characters'],'exact'),
 ('Modbus RTU','CRC truyền byte thấp trước','individual textbook observation',['low byte first'],'exact'),
 ('IEEE 802.3','khung MAC không gồm preamble và SFD','individual textbook observation',['excludes preamble/SFD'],'bound'),
 ('IEEE 802.3','khung cổ điển xét dữ liệu cùng PAD','individual textbook observation',['classic frame'],'bound'),
 ('MBP','MBP IEC 1158-2 theo giá trị ghi trong giáo trình','MBP IEC1158-2',['book_mbp'],'reported'),
 ('MBP','một đoạn mạng FISCO','MBP FISCO segment',['fisco_segment'],'bound'),
 ('MBP','trạm FISCO trong hoạt động bình thường','MBP FISCO station',['normal_operation','fisco_station'],'bound'),
 ('MBP','một đoạn mạng đơn','MBP segment',['single_segment'],'bound'),
 ('MBP','toàn mạng MBP theo giáo trình','MBP network',['book_mbp'],'bound'),
 ('MBP','dự phòng FDE trên mỗi đoạn theo giáo trình','MBP segment FDE',['book_fde_reserve_per_segment'],'exact'),
 ('CAN','khung dữ liệu CAN cổ điển chỉ xét trường dữ liệu','Classical CAN data frame',['classical_can','data_field_only'],'domain'),
 ('DeviceNet','miền mã MAC ID của nút','DeviceNet node',['mac_id'],'domain'),
 ('Modbus','thông điệp Modbus chuẩn xét trường địa chỉ kể cả broadcast không riêng unicast','Standard Modbus message',['standard_modbus','address_field_including_broadcast_not_unicast_only'],'domain'),
 ('Modbus ASCII','LRC đã giải mã','Modbus ASCII LRC',['decoded_lrc'],'exact'),
 ('Modbus ASCII','một byte dữ liệu được mã hóa','Modbus ASCII encoded byte',['encoded_data_byte'],'exact'),
 ('Modbus RTU','trường CRC của RTU','Modbus RTU CRC',['rtu_crc'],'exact'),
 ('Modbus RTU','thứ tự truyền trường CRC của RTU','Modbus RTU CRC',['rtu_crc'],'literal'),
 ('AS-i','khung lời gọi riêng của trạm chủ theo giáo trình','AS-i master call',['book_asi','individual_frame'],'exact'),
 ('AS-i','khung lời đáp riêng của trạm tớ theo giáo trình','AS-i slave reply',['book_asi','individual_frame'],'exact'),
 ('AS-i','khoảng nghỉ từ lời gọi đến lời đáp tính theo chu kỳ bit','AS-i call-to-reply gap',['bit_time_ratio','call_to_reply'],'domain'),
 ('Foundation Fieldbus','khung theo giáo trình chỉ xét dữ liệu người dùng','Foundation Fieldbus user data',['user_data_only','book_frame'],'bound'),
 ('Ethernet','MAC cổ điển không gắn thẻ chỉ tải hữu ích trường độ dài IEEE 802.3 không phải trường kiểu Ethernet II','Classic untagged Ethernet MAC',['classic_untagged','user_payload_only','IEEE_802_3_length_field_not_Ethernet_II_type_field'],'domain'),
 ('Ethernet','MAC cổ điển không gắn thẻ xét dữ liệu cùng PAD','Classic untagged Ethernet MAC',['classic_untagged','data_plus_pad'],'domain'),
 ('Ethernet','MAC cổ điển không gắn thẻ không gồm preamble và SFD','Classic untagged Ethernet MAC',['classic_untagged','mac_without_preamble_sfd'],'bound'),
 ('Ethernet','BEB bán song công CSMA/CD từ va chạm thứ 10 đến 15','Classic Ethernet BEB after tenth collision',['collision_count_10_to_15','half_duplex_csma_cd'],'domain'),
]
# Direct proposition syntax with every scope/guard retained. Exact object is part of
# the stated proposition (not a guessed answer); no ID or implicit opposite.
# For edges, caveats in the manifest are policy guards, not new facts inferred by parser.
EDGES=[
 ('Theo giới hạn tải trong sách RS-485 bị giới hạn bởi 32 tải đơn vị chứ không mặc định 32 thiết bị','RS-485','limited_by','giới hạn tải theo sách',['Không đồng nghĩa 32 thiết bị khi tải khác 1 UL.'],'32 tải đơn vị'),
 ('Theo mô hình FISCO trong sách MBP FISCO yêu cầu một nguồn mỗi đoạn','MBP FISCO','requires','mô hình FISCO trong sách',['Điều kiện an toàn cần kiểm tra riêng.'],'một nguồn mỗi đoạn'),
 ('Theo mô hình FISCO trong sách MBP FISCO yêu cầu thiết bị trường tiêu hao dòng thụ động','MBP FISCO','requires','mô hình FISCO trong sách',['Dòng cơ sở cố định ít nhất 10 mA theo sách.'],'thiết bị trường tiêu hao dòng thụ động'),
 ('Theo mô hình FISCO trong sách MBP FISCO yêu cầu trở đầu cuối thụ động tại mỗi đầu','MBP FISCO','requires','mô hình FISCO trong sách',['Không suy ra số trạm từ công suất đơn thuần.'],'trở đầu cuối thụ động tại mỗi đầu'),
 ('DeviceNet theo mô tả trong sách yêu cầu khung CAN chuẩn 11 bit','DeviceNet','requires','DeviceNet trong sách',['Không dùng CAN extended frame trong mô tả này.'],'khung CAN chuẩn 11 bit'),
 ('Trong khung Modbus ASCII mỗi byte được mã hóa thành hai ký tự ASCII hex','Modbus ASCII','encodes','khung ASCII',['Không coi mỗi byte là một ký tự trên dây.'],'mỗi byte thành hai ký tự ASCII hex'),
 ('Trong khung Modbus RTU mỗi byte được mã hóa thành một ký tự 8 bit dữ liệu','Modbus RTU','encodes','khung RTU',['UART còn start/parity/stop.'],'mỗi byte thành một ký tự 8 bit dữ liệu'),
 ('Theo sách giữa hai khung Modbus RTU cần khoảng trống 3,5 thời gian ký tự','Modbus RTU','requires','giữa hai khung theo sách',['Biên kết thúc và mở đầu có thể là cùng khoảng trống.'],'khoảng trống 3,5 thời gian ký tự'),
 ('Khi tính LRC Modbus ASCII loại trừ dấu đầu và cuối khung','Modbus ASCII LRC','excludes','tính LRC',['Chỉ địa chỉ, mã hàm, dữ liệu nhị phân.'],'dấu đầu và cuối khung'),
 ('Khi truyền CRC16 Modbus RTU trên dây byte thấp đi trước byte cao','Modbus RTU CRC','requires','truyền CRC16 trên dây',['Không suy ra tham số CRC chỉ từ mask.'],'byte thấp trước byte cao'),
 ('Trong một chu kỳ bus AS-i thông thường mỗi slave được hỏi tuần tự','AS-i','requires','một chu kỳ bus thông thường',['Tính thời gian cả khoảng nghỉ và trao đổi phụ.'],'mỗi slave được hỏi tuần tự'),
 ('Mạng AS-i mô tả trong sách bị giới hạn bởi 5 ms với 31 trạm tớ','AS-i','limited_by','mạng AS-i mô tả trong sách',['Không mặc định mọi cấu hình đời mới.'],'5 ms với 31 trạm tớ'),
 ('Trong Ethernet II ô hai byte sau địa chỉ mã hóa mã giao thức lớp trên','Ethernet II','encodes','ô hai byte sau địa chỉ',['IEEE 802.3 dùng độ dài dữ liệu trong đối chiếu sách.'],'mã giao thức lớp trên'),
 ('Khung MAC IEEE 802.3 cổ điển 10 Mbit/s yêu cầu PAD khi dữ liệu dưới 46 byte','IEEE 802.3 cổ điển','requires','MAC frame cổ điển 10 Mbit/s',['Không tính preamble và SFD vào 64 byte.'],'PAD khi dữ liệu dưới 46 byte'),
 ('Ethernet BEB CSMA/CD cổ điển có 1023 khe chờ tối đa từ va chạm thứ 10','Ethernet BEB','limited_by','CSMA/CD cổ điển',['Lần va chạm thứ 16 báo lỗi.'],'1023 khe chờ tối đa từ va chạm thứ 10'),
 ('Ethernet 100BASE-TX dùng mã hóa 4B5B theo sách','Ethernet 100BASE-TX','encodes','mã hóa mô tả sách',['16/32 tổ hợp biểu diễn dữ liệu; còn lại điều khiển.'],'4B5B'),
 ('DeviceNet theo sách hỗ trợ mô hình producer/consumer khi nhiều trạm dùng cùng dữ liệu nguồn','DeviceNet','supports','DeviceNet trong sách',['Nhiều trạm dùng cùng dữ liệu nguồn.'],'mô hình producer/consumer'),
 ('Mạch vòng INTERBUS hỗ trợ điểm-điểm và lặp tín hiệu từng thiết bị trong ví dụ 500 kbit/s và 400 m giữa hai thiết bị với cáp đôi xoắn','INTERBUS','supports','mạch vòng INTERBUS',['500 kbit/s, 400 m giữa hai thiết bị với cáp đôi xoắn trong ví dụ.'],'điểm-điểm và lặp tín hiệu từng thiết bị'),
 ('INTERBUS theo mô tả sách bị giới hạn bởi 256 trạm','INTERBUS','limited_by','mô tả sách',['Không khẳng định chuẩn đời mới.'],'256 trạm'),
]
