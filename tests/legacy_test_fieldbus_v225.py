import unittest
from fieldbus_v225 import candidate
class Test(unittest.TestCase):
    def q(self,stem,values):return {'question_type':'multi_answer','question':stem,'options':dict(zip('ABCDEF',values))}
    def test_membership(self):
        q=self.q('Theo giáo trình, các giao thức nào thuộc bus trường hoặc bus cảm biến/chấp hành?', ['P-NET; EIB','ATM, CAN','Bitbus, Modbus','FDDI'])
        self.assertEqual(candidate(q)['answer'],'A,C')
        q['options']=dict(zip('ABCD',reversed(list(q['options'].values()))));self.assertEqual(candidate(q)['answer'],'B,D')
    def test_unknown_and_scope(self):
        s='Chọn các hệ thống thuộc bus trường hay bus cảm biến/chấp hành.'
        opts=['AS-i','P-NET','FDDI','CAN']
        self.assertEqual(candidate(self.q(s,opts))['answer'],'A,B,D')
        for stem in (s.replace('thuộc','không thuộc'),s.replace('bus trường hay bus cảm biến/chấp hành','bus hệ thống'),s.replace('thuộc','chỉ thuộc'),s.replace('thuộc','thuộc chuẩn IEC 61158 và thuộc')):
            self.assertEqual(candidate(self.q(stem,opts))['status'],'unsupported')
        self.assertEqual(candidate(self.q(s,['CAN','PROFIBUS','EtherCAT','FDDI']))['status'],'unsupported')
        self.assertEqual(candidate(self.q(s,['CAN','PROFIBUS','FDDI','CAN']))['status'],'unsupported')
        self.assertEqual(candidate(self.q(s,['CAN','PROFIBUS','EIB','AS-i']))['status'],'unsupported')
if __name__=='__main__':unittest.main()
