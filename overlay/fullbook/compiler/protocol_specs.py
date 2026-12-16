"""Scoped scalar routes. Protocol-specific formulas come from v3.1, not this lexicon.
Each tuple: semantic output, slots, target aliases, required marker groups, subject.
A marker group is a disjunction; all groups must be evidenced. No option values.
"""
ROLES={
 'devices':('count',('số bộ thu','bộ thu','bộ thu giống nhau','thiết bị thu','số thiết bị')),
 'per_device':('load',('tải mỗi bộ thu','tải mỗi thiết bị','mỗi bộ','mỗi bộ thu','mỗi thiết bị','tải đơn vị mỗi bộ thu')),
 'limit':('load',('giới hạn tải','tổng tải tối đa','tải tối đa cho phép')),
 'stations':('count',('số trạm','trạm','thiết bị')),
 'per_station':('current',('mỗi trạm tiêu thụ','dòng mỗi trạm','dòng tiêu thụ mỗi trạm','mỗi thiết bị dùng','dòng tiêu thụ mỗi thiết bị')),
 'reserve':('current',('phần dự trữ tổng cộng','dòng dự trữ','dự trữ','phần dự phòng','dự trữ tổng cộng')),
 'payload_bytes':('byte_count',('dữ liệu hữu ích','payload','trường dữ liệu hữu ích','phần tải hữu ích')),
 'data_bytes':('byte_count',('trường dữ liệu','dữ liệu','phần dữ liệu')),
 'rows':('count',('số hàng','hàng','hàng bit')),
 'cols':('count',('số cột','cột','cột bit')),
 'count':('count',('số điện trở','điện trở','điện trở giống nhau')),
 'start':('bit_count',('start','bit khởi đầu','bit bắt đầu','bit start')),
 'data':('bit_count',('data','bit dữ liệu','dữ liệu')),
 'parity':('bit_count',('parity','bit chẵn lẻ','bit parity')),
 'stop':('bit_count',('stop','bit dừng','bit stop')),
 'data_bits':('bit_count',('dữ liệu','bit dữ liệu','dữ liệu nguồn')),
 'bits':('count',('bit tự do','số bit tự do','bit địa chỉ tự do')),
}
# (condition ID suffix, allowed complete phrase). Subject and target are verified
# separately. Scope statements are never inferred from merely finding a token.
PROTOCOL={
 'rs485_load':('load',('devices','per_device'),('tổng tải đơn vị','tổng tải đơn vị RS-485','tổng tải đơn vị của các bộ thu','tổng số unit load'),{},r'(?:đoạn|bus|mạng) RS-485'),
 'rs485_max_devices':('count',('limit','per_device'),('số thiết bị tối đa theo tải đơn vị','số bộ thu tối đa theo tải đơn vị'),{},r'(?:đoạn|bus|mạng) RS-485'),
 'mbp_current':('current',('stations','per_station','reserve'),('tổng dòng tiêu hao đoạn MBP','tổng dòng cần cấp','tổng dòng tiêu thụ','dòng tổng yêu cầu'),{},r'(?:đoạn|bus|mạng) MBP'),
 'ethernet_frame':('byte_count',('payload_bytes',),('chiều dài MAC frame Ethernet','kích thước MAC','kích thước khung MAC','chiều dài khung MAC'),{
  'classic_untagged_mac':('cổ điển không VLAN','Ethernet cổ điển không gắn thẻ VLAN','khung cổ điển không VLAN','không VLAN kiểu cổ điển'),
  'mac_scope':('gồm header, padding và FCS, không tính preamble hay IFG','chỉ từ địa chỉ đích đến hết FCS','không tính preamble và IFG','tính cả padding và FCS, bỏ qua preamble và IFG')},r'khung (?:MAC Ethernet|Ethernet MAC)'),
 'ethernet_padding':('byte_count',('payload_bytes',),('số byte PAD Ethernet','số byte padding','số byte chèn PAD'),{
  'classic_untagged_mac':('cổ điển không VLAN','Ethernet cổ điển không gắn thẻ VLAN','khung cổ điển không VLAN')},r'khung (?:MAC Ethernet|Ethernet MAC)'),
 'parity_2d_size':('bit_count',('rows','cols'),('tổng số bit của khối sau mã hóa','tổng số bit sau mã hóa','kích thước khối sau thêm parity','số bit của ma trận sau mã hóa'),{
  'parity_row_column_corner':('thêm hàng, cột parity và bit góc','thêm một hàng và một cột parity cùng bit góc','bổ sung hàng kiểm tra, cột kiểm tra và ô góc','thêm hàng parity, cột parity và bit góc')},r'(?:khối dữ liệu|ma trận dữ liệu|ma trận nguồn)'),
 'modbus_rtu_bytes':('byte_count',('data_bytes',),('tổng số byte của bản tin','số byte khung RTU','chiều dài bản tin RTU','tổng số byte của khung RTU'),{
  'rtu_message_scope':('cộng địa chỉ, mã hàm, CRC','gồm địa chỉ, mã hàm và CRC','thêm địa chỉ, mã hàm và CRC','chỉ gồm địa chỉ, mã hàm, dữ liệu và CRC')},r'(?:bản tin|khung|bức điện) Modbus RTU'),
 'parallel_termination':('resistance',('count','resistance'),('điện trở tương đương','trở tương đương chặn đầu cuối'),{
  'equal_parallel_resistors':('giống nhau mắc song song','các điện trở bằng nhau mắc song song','mắc song song các điện trở bằng nhau')},r'(?:mạch điện trở|mạch chặn đầu cuối|mạch)'),
 'uart_length':('bit_count',('start','data','parity','stop'),('số bit ký tự UART','độ dài ký tự nối tiếp','tổng số bit một ký tự','chiều dài ký tự UART'),{},r'(?:ký tự UART|khung UART|UART)'),
 'encoding_4b5b':('bit_count',('data_bits',),('chiều dài sau mã hóa 4B5B','số bit sau mã hóa','tổng số bit mã hóa'),{
  'complete_4b_groups':('chỉ các nhóm 4 bit đầy đủ, không thêm nhóm điều khiển','không thêm nhóm điều khiển','các nhóm 4 bit đầy đủ, không có nhóm điều khiển')},r'(?:mã hóa 4B5B|bộ mã 4B5B)'),
 'address_space':('count',('bits',),('số tổ hợp địa chỉ','không gian địa chỉ','số tổ hợp bit địa chỉ'),{
  'free_bits_not_nodes':('chỉ đếm tổ hợp bit, không đếm số trạm','tất cả bit đều tự do')},r'(?:trường địa chỉ|địa chỉ)'),
}
# Extra slot grammar for phrases where a unit-bearing bit count is followed by role.
# Normal numeric quantity syntax is still validated centrally.
SLOT_PATTERNS={
 'start':('bit khởi đầu','bit bắt đầu','bit start'),
 'data':('bit dữ liệu',), 'parity':('bit parity','bit chẵn lẻ'), 'stop':('bit stop','bit dừng'),
}
