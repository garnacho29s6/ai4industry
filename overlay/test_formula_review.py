import unittest
import calc_formula_review as c
from test_v214 import q
from ai4industry.competition import parse_raw
class T(unittest.TestCase):
 def check(self,s,opts,a):self.assertEqual(c.candidate(q(s,opts)).get('answer'),a,(s,c.candidate(q(s,opts))))
 def no(self,s,opts):self.assertNotEqual(c.candidate(q(s,opts))['status'],'solved')
 def test_ft2(self):self.check('Mã FT2 có 9 byte dữ liệu. Tổng số bit của bức điện là bao nhiêu?',['72 bit','80 bit','88 bit','96 bit'],'B')
 def test_ft2_inverse(self):self.check('Mã FT2 bức điện dài 96 bit. Số byte dữ liệu là bao nhiêu?',['10 byte','11 byte','12 byte','13 byte'],'B')
 def test_ft2_domain(self):self.no('Mã FT2 có 16 byte dữ liệu. Tổng số bit là bao nhiêu?',['128','136','144','152'])
 def test_ft2_noninteger(self):self.no('Mã FT2 bức điện dài 97 bit. Số byte dữ liệu là bao nhiêu?',['10','11','12','13'])
 def test_mbp(self):self.check('Đoạn mạng MBP có 12 trạm, mỗi trạm tiêu thụ 15 mA, dự trữ FDE 9 mA. Tổng dòng tiêu thụ là bao nhiêu?',['189 mA','180 mA','192 mA','181 mA'],'A')
 def test_mbp_units(self):self.check('Đoạn mạng MBP có 12 trạm, mỗi trạm tiêu thụ 0,015 A, dự trữ FDE 9 mA. Tổng dòng tiêu thụ là bao nhiêu?',['0,189 A','0,18 A','192 mA','181 mA'],'A')
 def test_mbp_missing(self):self.no('Đoạn mạng MBP có 12 trạm, mỗi trạm tiêu thụ 15 mA. Tổng dòng tiêu thụ là bao nhiêu?',['189 mA','180 mA','192 mA','181 mA'])
 def test_ascii(self):self.check('Khung Modbus ASCII có 7 byte dữ liệu. Tổng số ký tự ASCII của khung là bao nhiêu?',['21','23','24','25'],'B')
 def test_rtu(self):self.check('Khung Modbus RTU có 9 byte dữ liệu. Tổng số bit của khung (không tính khoảng lặng và bit đóng khung ký tự) là bao nhiêu?',['96 bit','104 bit','112 bit','120 bit'],'B')
 def test_rtu_bytes(self):self.check('Khung Modbus RTU có 9 byte dữ liệu. Tổng số byte của khung (không tính khoảng lặng) là bao nhiêu?',['12 byte','13 byte','14 byte','15 byte'],'B')
 def test_gap(self):self.check('Modbus RTU, thời gian ký tự là 2 ms. Khoảng lặng tối thiểu giữa hai khung là bao nhiêu?',['3 ms','5 ms','7 ms','9 ms'],'C')
 def test_rz(self):self.check('Mã RZ có tần số nhịp bus là 8 kHz. Tần số cao nhất của tín hiệu là bao nhiêu?',['4 kHz','8 kHz','16 kHz','32 kHz'],'B')
 def test_rz_wrong_unit(self):self.no('Mã RZ có tần số nhịp bus là 8 kHz. Tần số cao nhất của tín hiệu là bao nhiêu?',['4 kHz','8 kbit/s','16 kHz','32 kHz'])
 def test_vcm(self):self.check('Truyền dẫn chênh lệch đối xứng, V_A = 5 V; V_B = -1 V. Tính V_CM?',['1 V','2 V','3 V','4 V'],'B')
 def test_preamble(self):self.check('Ethernet 10 Mbit/s, thời gian truyền 7 byte mở đầu là bao nhiêu?',['5,6 μs','6,4 μs','51,2 μs','7 μs'],'A')
 def test_addresses(self):self.check('Ethernet dùng 46 bit cho địa chỉ toàn cầu. Số địa chỉ có thể có chính xác là bao nhiêu?',['70368744177664','70368744177663','46','48'],'A')
 def test_rs422(self):self.check('RS-422 với R_T = 100 Ω, T_B = 10 μs. Thời gian quá độ đầu ra tối đa là bao nhiêu?',['1 μs','2 μs','3 μs','4 μs'],'A')
 def test_rs485(self):self.check('RS-485 với R_LOAD = 54 Ω, C_LOAD = 54 pF, T_B = 10 μs. Thời gian quá độ đầu ra tối đa là bao nhiêu?',['1 μs','2 μs','3 μs','4 μs'],'C')
 def test_rs485_missing(self):self.no('RS-485 với R_LOAD = 54 Ω, T_B = 10 μs. Thời gian quá độ đầu ra tối đa là bao nhiêu?',['1 μs','2 μs','3 μs','4 μs'])
 def test_can(self):self.check('Khung dữ liệu CAN chuẩn có 5 byte dữ liệu. Tổng số bit của khung (không tính bit nhồi và khoảng cách giữa khung) là bao nhiêu?',['80 bit','84 bit','88 bit','92 bit'],'B')
 def test_can_extended(self):self.check('Khung dữ liệu CAN mở rộng có 5 byte dữ liệu. Tổng số bit của khung (không tính bit nhồi và khoảng cách giữa khung) là bao nhiêu?',['100 bit','104 bit','108 bit','112 bit'],'B')
 def test_can_missing(self):self.no('Khung dữ liệu CAN chuẩn có 5 byte dữ liệu. Tổng số bit của khung là bao nhiêu?',['80','84','88','92'])
 def test_parity(self):self.check('Parity hai chiều, ma trận dữ liệu có 3 hàng và 5 cột. Tổng số bit sau khi thêm hàng và cột parity là bao nhiêu?',['15','18','24','30'],'C')
 def test_beb(self):self.check('BEB Ethernet, hai trạm đã xung đột lần đầu. Xác suất hai trạm tiếp tục xung đột đến lần thứ 4 là bao nhiêu?',['1/8','1/16','1/32','1/64'],'D')
 def test_duplicate(self):self.no('Khung Modbus ASCII có 7 byte dữ liệu. Tổng số ký tự ASCII của khung là bao nhiêu?',['23','23 ký tự','24','25'])
 def test_vision(self):self.assertNotEqual(c.candidate(q('Mã FT2 có 9 byte dữ liệu. Tổng số bit là bao nhiêu?',['72','80','88','96'],desc='hình'))['status'],'solved')
 def test_quick(self):
  import os
  try:a,_=parse_raw('sc Mã FT2 có 9 byte dữ liệu. Tổng số bit là bao nhiêu? a, 72 bit; b, 80 bit; c, 88 bit; d, 96 bit')
  except ValueError:
   if os.environ.get('AI4I_REQUIRE_QUICK')=='1':raise
   self.skipTest('handoff parser does not support comma Quick Mode; require actual FTReady check')
  self.assertEqual(c.candidate(a).get('answer'),'B')
 def test_quick_without_semicolon(self):
  import os
  try:a,_=parse_raw('sc Mã FT2 có 9 byte dữ liệu. Tổng số bit là bao nhiêu? a, 72 bit b, 80 bit c, 88 bit d, 96 bit')
  except ValueError:
   if os.environ.get('AI4I_REQUIRE_QUICK')=='1':raise
   self.skipTest('legacy handoff parser lacks comma Quick Mode')
  self.assertEqual(c.candidate(a).get('answer'),'B')
 def test_frequency_case(self):self.no('Mã RZ có tần số nhịp bus là 8 mHz. Tần số cao nhất của tín hiệu là bao nhiêu?',['4 MHz','8 MHz','16 MHz','32 MHz'])
 def test_time_case(self):self.no('Modbus RTU, thời gian ký tự là 2 Ms. Khoảng lặng tối thiểu giữa hai khung là bao nhiêu?',['3 ms','5 ms','7 ms','9 ms'])
 def test_standard_raw(self):
  a,_=parse_raw('Mã FT2 có 9 byte dữ liệu. Tổng số bit là bao nhiêu?\nA. 72 bit\nB. 80 bit\nC. 88 bit\nD. 96 bit');self.assertEqual(c.candidate(a).get('answer'),'B')
 def test_rtu_bit_ambiguous(self):self.no('Khung Modbus RTU có 9 byte dữ liệu. Tổng số bit của khung (không tính khoảng lặng) là bao nhiêu?',['96 bit','104 bit','112 bit','120 bit'])
if __name__=='__main__':unittest.main()
