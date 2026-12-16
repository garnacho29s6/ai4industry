"""Actual FTReady parser boundary; run inside candidate image without GPU/model load."""
import sample_parser as sp
import v215_overlay
sp.install();v215_overlay.install('v215_balanced')
from ai4industry import engine
from ai4industry.scoring import parse
import v29_overlay
cases=[
 ('Chọn 1 đáp án','single_choice','Khung gồm 16 byte dữ liệu và 4 byte phụ trợ được truyền với tốc độ 1 Mbit/s. Tính thời gian phát cả khung?',{'A':'160 μs','B':'320 μs','C':'16 μs','D':'140 μs'}),
 ('Chọn nhiều đáp án','multi_answer','Chọn các số nguyên dương?',{'A':'1','B':'-2','C':'3','D':'-4'}),
 ('Đúng/sai','true_false','Một byte có 8 bit.',{'A':'Đúng','B':'Sai'}),
]
for tag,kind,stem,opts in cases:
    options='\n'.join(k+'. '+v for k,v in opts.items())
    old=f'Câu 1. ({tag})\n{stem}\n{options}'
    new=('' if kind=='single_choice' else '['+tag+'] ')+'Câu hỏi: '+stem+'\nĐáp án:\n'+options
    official={'single_choice':'Câu hỏi: '+stem+'\nĐáp án:\n'+options,
              'multi_answer':'1. MCQ\nCÂU HỎI [CÓ NHIỀU ĐÁP ÁN ĐÚNG]: '+stem+'\nĐáp án:\n'+options,
              'true_false':'2. T/F\nCâu hỏi (đúng hay sai?): '+stem}[kind]
    variant={'single_choice':'**Câu hỏi [CHỈ CHỌN MỘT ĐÁP ÁN]:** '+stem+'\nĐáp án:\n'+options,
             'multi_answer':'Câu hỏi (Nhiều câu trả lời đúng): '+stem+'\nĐáp án:\n'+options,
             'true_false':'Câu hỏi [Xác định mệnh đề đúng hay sai]: '+stem}[kind]
    for raw in (old,new,official,variant):
        with sp.structured_request(raw) as public:
            assert public=={'question_type':kind,'question':stem,'options':opts},public
            q,p=sp.engine_probe(raw)
            assert q['question_type']==kind and q['options']==opts and sp.stemnorm(q['question'])==sp.stemnorm(stem),(q,p)
            assert p['structured_layout_verified'] and p['validation_error'] is None,p
            if kind=='single_choice':
                token=sp._scope.set(sp.split_sample(raw))
                try:
                    q=engine.validate_question(q);r=v29_overlay.candidate(q,formula=True,facts=True,rules=True)
                    assert r.get('answer')=='A' and parse('A',q) is not None,r
                finally:sp._scope.reset(token)
    print('NATIVE BTC PASS',kind,flush=True)
print('BTC NATIVE PARSER + CALC CPU GATE PASS',flush=True)
