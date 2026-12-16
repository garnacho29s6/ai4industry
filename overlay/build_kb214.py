'''Source-only compiler. Run with D1_draft/blocks.jsonl and original PDF. No question inputs.'''
import json,sys,hashlib,re
from pathlib import Path
blocks={x['id']:x for x in map(json.loads,Path(sys.argv[1]).read_text().splitlines())}; pdf=Path(sys.argv[2]); H=hashlib.sha256(pdf.read_bytes()).hexdigest()
records=[]
def fact(id,b,subject,relation,value,unit='',aliases=(),visual=False,kind='number'):
 x=blocks[b];records.append(dict(id=id,subject=subject.split('|'),relation=relation.split('|'),value=value,unit=unit,aliases=list(aliases),kind=kind,source=dict(document=pdf.name,sha256=H,block_id=b,pdf_pages=x['pdf_pages'],section=x['heading_path'],excerpt=x['text'],verification='PDF visual + OCR' if visual else 'OCR source text; visual not independently checked')))
# Text-backed single-valued relations. Historic textbook scope is preserved.
fact('osi.count','b00253','mô hình osi|mô hình iso/osi|osi|iso/osi|mô hình quy chiếu osi','số lớp|số tầng|có bao nhiêu lớp|gồm bao nhiêu lớp|có mấy lớp|gồm mấy lớp|được chia thành bao nhiêu lớp',7,'lớp')
for i,vi,en in [(1,'vật lý','physical'),(2,'liên kết dữ liệu','data link'),(3,'mạng','network'),(4,'vận chuyển','transport'),(5,'kiểm soát nối','session'),(6,'biểu diễn dữ liệu','presentation'),(7,'ứng dụng','application')]:
 fact('osi.layer'+str(i),'b00257',f'lớp {vi} trong mô hình osi|tầng {vi} trong osi|lớp {en} trong osi|lớp {vi} của osi','là lớp thứ mấy|là lớp số mấy|có số thứ tự bao nhiêu|là tầng thứ mấy|thuộc lớp số mấy',i,'lớp',visual=True)
 fact('osi.name'+str(i),'b00257',f'lớp {i} trong mô hình osi|lớp {i} của osi|tầng {i} của osi|lớp thứ {i} trong osi','là lớp gì|là lớp nào|có tên là gì|được gọi là gì',vi,aliases=[f'lớp {vi}',en,f'{en} layer',f'tầng {vi}'],visual=True,kind='text')
fact('parity.1d.hd','b00441','phương pháp bit chẵn lẻ một chiều|phương pháp parity một chiều|mã parity một chiều|bit chẵn lẻ một chiều|phương pháp bit chẵn lẻ 1 chiều','khoảng cách hamming|khoảng cách hamming bằng bao nhiêu|có khoảng cách hamming là bao nhiêu|có khoảng cách hamming bằng bao nhiêu',2,'bit')
fact('parity.2d.hd','b00452','phương pháp bit chẵn lẻ hai chiều|phương pháp parity hai chiều|mã parity hai chiều|bit chẵn lẻ hai chiều|phương pháp bit chẵn lẻ 2 chiều','khoảng cách hamming|khoảng cách hamming bằng bao nhiêu|có khoảng cách hamming là bao nhiêu|có khoảng cách hamming bằng bao nhiêu',4,'bit')
fact('rs485.stations','b00588','một đoạn rs-485 không có bộ lặp|một đoạn rs-485 không dùng bộ lặp|một đoạn rs485 không có bộ lặp|một đoạn mạng rs-485 không dùng bộ lặp','số trạm tối đa|có tối đa bao nhiêu trạm|hỗ trợ tối đa bao nhiêu trạm|ghép nối tối đa bao nhiêu trạm',32,'trạm')
fact('rs485.length','b00602','một đoạn mạng rs-485|một đoạn rs-485','khoảng cách tối đa giữa hai trạm đầu cuối|chiều dài tối đa của đoạn mạng',1200,'m')
fact('mbp.rate','b00629','mbp|kỹ thuật truyền dẫn mbp','tốc độ truyền|tốc độ truyền là bao nhiêu|có tốc độ truyền bao nhiêu|tốc độ bit',31250,'bit/s')
fact('mbp.code','b00629','mbp|kỹ thuật truyền dẫn mbp','dùng mã nào|sử dụng mã hóa bit nào|sử dụng mã gì|phương pháp mã hóa bit', 'Manchester',aliases=['mã manchester','mã hóa manchester'],kind='text')
fact('mbp.term','b00629','mbp|kỹ thuật truyền dẫn mbp','điện trở đầu cuối|trở đầu cuối|trở đầu cuối là bao nhiêu',100,'Ω')
fact('profibus.fdl','b00870','profibus','lớp liên kết dữ liệu được gọi là gì|lớp liên kết dữ liệu có tên là gì|lớp liên kết dữ liệu là gì','FDL',aliases=['fieldbus data link','lớp fdl'],kind='text')
fact('can.std.id','b01052','khung chuẩn can|khung can chuẩn|khung chuẩn can2.0a|khung chuẩn của can','độ dài mã căn cước|độ dài mã định danh|mã căn cước dài bao nhiêu bit|mã định danh dài bao nhiêu bit|có mã định danh bao nhiêu bit',11,'bit')
fact('can.ext.id','b01052','khung mở rộng can|khung can mở rộng|khung mở rộng can2.0b|khung mở rộng của can','độ dài mã căn cước|độ dài mã định danh|mã căn cước dài bao nhiêu bit|mã định danh dài bao nhiêu bit|có mã định danh bao nhiêu bit',29,'bit')
fact('asi.slaves','b01319','mạng as-i theo giáo trình|mạng as-i phiên bản 31 địa chỉ|mạng as-i cơ bản','số trạm tớ tối đa|có tối đa bao nhiêu trạm tớ|hỗ trợ tối đa bao nhiêu trạm tớ',31,'trạm')
fact('asi.devices','b01319','mạng as-i theo giáo trình|mạng as-i phiên bản 31 địa chỉ|mạng as-i cơ bản','số thiết bị tối đa|hỗ trợ tối đa bao nhiêu thiết bị',124,'thiết bị')
fact('asi.length','b01319','mạng as-i không dùng bộ lặp hoặc bộ mở rộng|mạng as-i không có bộ lặp và bộ mở rộng','chiều dài cáp tối đa|chiều dài tổng cộng tối đa của cáp truyền',100,'m')
fact('asi.master.bits','b01325','bức điện trạm chủ as-i|bức điện của trạm chủ as-i|bức điện gửi của trạm chủ as-i','chiều dài|dài bao nhiêu bit|gồm bao nhiêu bit|có bao nhiêu bit',14,'bit')
fact('asi.slave.bits','b01325','bức điện trả lời của trạm tớ as-i|bức điện trả lời trạm tớ as-i','chiều dài|dài bao nhiêu bit|gồm bao nhiêu bit|có bao nhiêu bit',7,'bit')
fact('asi.addr.bits','b01325','ô địa chỉ trạm tớ trong bức điện trạm chủ as-i|trường địa chỉ trong bức điện trạm chủ as-i','chiều dài|dài bao nhiêu bit|gồm bao nhiêu bit|có bao nhiêu bit',5,'bit')
fact('asi.slave.data','b01325','ô thông tin trong bức điện trả lời as-i|trường dữ liệu trong bức điện trả lời as-i','chiều dài|dài bao nhiêu bit|gồm bao nhiêu bit|có bao nhiêu bit',4,'bit')
fact('ff.data','b01388','bức điện foundation fieldbus theo giáo trình','dữ liệu sử dụng tối đa|độ dài dữ liệu sử dụng tối đa',251,'byte')
fact('eth.preamble','b01460','preamble ethernet|phần mở đầu ethernet không kể sfd|dãy bit mở đầu ethernet không kể sfd','chiều dài|dài bao nhiêu byte|gồm bao nhiêu byte|có bao nhiêu byte',7,'byte')
fact('eth.sfd','b01460','sfd ethernet|byte sfd của ethernet','chiều dài|dài bao nhiêu byte|gồm bao nhiêu byte|có bao nhiêu byte',1,'byte')
fact('eth.min','b01465','khung mac ethernet không kể preamble và sfd|khung mac ethernet không kể phần mở đầu và sfd|khung mac theo ieee 802.3','chiều dài tối thiểu|kích thước tối thiểu|có chiều dài tối thiểu bao nhiêu byte',64,'byte')
fact('eth.data.min','b01465','ô dữ liệu ethernet kể cả pad|ô dữ liệu của khung mac ethernet kể cả pad','chiều dài tối thiểu|kích thước tối thiểu|có chiều dài tối thiểu bao nhiêu byte',46,'byte')
fact('eth.slot','b01471','khe thời gian ethernet csma/cd','độ dài tính theo thời gian bit|bằng bao nhiêu thời gian bit',512,'thời gian bit')
fact('eth.beb','b01471','binary exponential backoff của ethernet sau mười lần xung đột|cơ chế backoff ethernet sau 10 lần xung đột','số khe thời gian chờ tối đa|giới hạn số khe thời gian chờ',1023,'khe')
fact('opc.base','b01601','opc cổ điển|opc theo giáo trình','dựa trên mô hình nào|dựa trên công nghệ nào|xây dựng trên mô hình đối tượng thành phần nào','COM/DCOM',aliases=['(d)com','dcom/com','com','mô hình com/dcom'],kind='text')
# Formula inventory: candidate references across all chapters, not executable rules.
rx=re.compile(r'\$[^$\n]{1,300}\$|\\(?:frac|sqrt|times|cdot|sum|log|leq|geq)|(?:công thức|biểu thức|tính theo|được tính|tỉ số|tỷ số|tỉ lệ|tỷ lệ)',re.I)
inv=[]
for x in blocks.values():
 if rx.search(x['text']):inv.append(dict(block_id=x['id'],pdf_pages=x['pdf_pages'],chapter=x['chapter'],section=x['heading_path'],text=x['text'],status='candidate_not_executable'))
Path('facts_v214.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));Path('formula_catalog_v214.json').write_text(json.dumps(dict(document_sha256=H,blocks_scanned=len(blocks),candidate_blocks=inv),ensure_ascii=False,indent=2));print('facts',len(records),'inventory',len(inv),'blocks',len(blocks))
