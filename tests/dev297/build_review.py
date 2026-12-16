"""Reviewed transcription, not an automatic data-mining/promotion script.
Only rebuild after visually reviewing the pinned source and comparing each expected value.
"""
import hashlib,json
from pathlib import Path
from fractions import Fraction
from fullbook.bridge import BASE,blocks,SOURCE_HASH,verify_bank
from fullbook.compiler.contract import records
from fullbook.compiler.universal_knowledge import knowledge,eligible
from audit296 import digest,source_check
from fullbook.compiler.text_reasoning import issue_pages
HERE=Path(__file__).resolve().parent

def build():
    verify_bank(); kb=knowledge(); b=blocks(); binding={'matched_blocks':frozenset(b),'matched_assets':frozenset()}; out=[]
    def add(i,expected,entity,attribute,scope,context,dimension,value,mode,relation='eq',note='',kind='facts'):
        r=records(kind)[i]; src=r['source']; assert source_check(src),i
        issue=bool(set(src['pdf_pages']) & issue_pages())
        cell_ref=r.get('table_cell');cell=None
        if issue:
            # Narrow exception to the old page-level quarantine: only reviewed literal
            # table coordinates, never a general physical or formula assertion.
            assert kind=='facts' and mode=='reported' and cell_ref and cell_ref['table_id'] in ('table_b00634','table_b00637','table_b00640') and src['pdf_pages'] in ([114],[115]),i
            cell=records('table_cells')[f"{cell_ref['table_id']}:{cell_ref['row_index_0based']}:{cell_ref['column_index_0based']}"]
            assert cell['review_status'] in ('exact_normalized_match','v2_independent_normalized_match','format_equivalent_reviewed') and cell['value']==expected and cell['source']==src and cell['automatic_answer_allowed'] is False,i
        assert r['automatic_answer_allowed'] is False and not r.get('contradiction'),i
        if kind=='facts':assert r['value']==expected,(i,r['value'],expected)
        else:assert r['object']==expected and r['polarity']=='positive_relation',i
        if (r.get('table_cell') or kind=='relationships') and not issue:assert eligible(kb.rows[(kind,i)],binding),i
        out.append(dict(id=i,kind=kind,entity=entity,attribute=attribute,scope=scope,context=context,dimension=dimension,value=value,mode=mode,relation=relation,note=note,record_sha256=digest(r),source=src,block_hashes={k:digest(b[k]) for k in src['block_ids']},page_hashes={str(p):hashlib.sha256((BASE/'evidence_pages'/f'pdf_{p}.png').read_bytes()).hexdigest() for p in src['pdf_pages']},automatic_answer_allowed=False,local_table_review={'cell_id':cell['id'],'cell_sha256':digest(cell),'policy':'reported_only_not_page_release'} if cell else None))
    # Bảng 3.1: exact printed entries, not a claim about every cable manufactured.
    for ri,(attr,dim,vals) in enumerate([
       ('wire cross section','area_mm2',['0.08','0.13','0.2','0.32','0.50']),
       ('wire diameter','diameter_mm',['0.32','0.40','0.51','0.64','0.80']),
       ('wire resistance per length','resistance_ohm_per_m',['0.436','0.280','0.178','0.106','0.070'])],1):
        for ci,(awg,val) in enumerate(zip([28,26,24,22,20],vals),1):
            add(f'b00674_r{ri}_c{ci}',val,'STP',attr,'table 3.1',{'awg':str(awg)},dim,val,'reported',note='Thông số ví dụ cáp STP, không tổng quát cho mọi dây AWG.')
    # Bảng 4.1: grouped data rate headers. Never interpolate unlisted rates.
    for ci,(rates,val) in enumerate([(['9.6','19.2','45.45','93.75'],'1200'),(['187.5'],'1000'),(['500'],'400'),(['1500'],'200'),(['3000','6000','12000'],'100')],1):
        for rate in rates:
            add(f'b00876_r1_c{ci}',val,'PROFIBUS','segment length limit','table 4.1',{'cable':'STP A','rate_kbit_s':rate},'distance_m',val,'reported',note='Chiều dài tối đa một đoạn theo đúng tốc độ được liệt kê; không nội suy.')
    # Bảng 4.9: keep description, AWG and area as distinct attributes.
    for ri,(c,desc,size,awg,area,length) in enumerate([
      ('A','Đôi dây xoắn STP',r'#18 AWG ($0{,}8\text{ mm}^2$)','18','0.8','1900'),
      ('B','Đôi dây xoắn nhiều lõi có bọc lót',r'#22 AWG ($0{,}32\text{ mm}^2$)','22','0.32','1200'),
      ('C','Đôi dây xoắn nhiều lõi không bọc lót',r'#26 AWG ($0{,}13\text{ mm}^2$)','26','0.13','400'),
      ('D','Cáp trơn nhiều lõi, một lớp bọc lót',r'#16 AWG ($1{,}25\text{ mm}^2$)','16','1.25','200')],1):
        ctx={'cable_type':c}
        add(f'b01371_r{ri}_c1',desc,'Foundation Fieldbus','cable description','table 4.9',ctx,'literal',desc,'reported')
        add(f'b01371_r{ri}_c2',size,'Foundation Fieldbus','wire gauge','table 4.9',ctx,'count',awg,'reported')
        add(f'b01371_r{ri}_c2',size,'Foundation Fieldbus','wire cross section','table 4.9',ctx,'area_mm2',area,'reported')
        add(f'b01371_r{ri}_c3',length+' m','Foundation Fieldbus','cable length limit','table 4.9',ctx,'distance_m',length,'reported')
    add('b00559_r5_c3','2500 pF','RS-232','load capacitance limit','table 2.2',{},'capacitance_pf','2500','reported',note='Cột tối đa; không phải điện dung thực tế.')
    add('b00559_r8_c2','−3 V','RS-232','logic 1 threshold printed minimum','table 2.2',{},'voltage_v','-3','reported',note='Chỉ giá trị ghi cột tối thiểu. Không suy ra miền điện áp logic 1 từ nhãn cột.')
    # Printed bipolar notation is NOT a continuous interval, nor an unsigned scalar.
    for i,raw,entity,attr,scope,ctx,dim,val in [
      ('b00577_r1_c3','±10 V','RS-422','open circuit output voltage printed maximum','table 2.3',{},'bipolar_voltage_v','10'),
      ('b00577_r2_c2','±2 V','RS-422','loaded output voltage printed minimum','table 2.3',{'R_T_ohm':'100'},'bipolar_voltage_v','2'),
      ('b00577_r4_c3','±150 mA','RS-422','short circuit output current printed maximum','table 2.3',{},'bipolar_current_ma','150'),
      ('b00577_r5_c3',r'$10\%\, T_B^*$','RS-422','output transition time printed maximum','table 2.3',{'R_T_ohm':'100'},'bit_time_ratio','0.1'),
      ('b00577_r6_c3','±3 V','RS-422','output common mode voltage printed maximum','table 2.3',{'R_T_ohm':'100'},'bipolar_voltage_v','3'),
      ('b00577_r7_c3','±200 mV','RS-422','input sensitivity printed maximum','table 2.3',{'VCM_range_v':'-7..7'},'bipolar_voltage_v','0.2'),
      ('b00586_r1_c2','±1,5 V','RS-485','open circuit output voltage printed minimum','table 2.4',{},'bipolar_voltage_v','1.5'),
      ('b00586_r1_c3','±6 V','RS-485','open circuit output voltage printed maximum','table 2.4',{},'bipolar_voltage_v','6'),
      ('b00586_r2_c2','±1,5 V','RS-485','loaded output voltage printed minimum','table 2.4',{'R_LOAD_ohm':'54'},'bipolar_voltage_v','1.5'),
      ('b00586_r2_c3','±5 V','RS-485','loaded output voltage printed maximum','table 2.4',{'R_LOAD_ohm':'54'},'bipolar_voltage_v','5'),
      ('b00586_r3_c3','±250 mA','RS-485','short circuit output current printed maximum','table 2.4',{},'bipolar_current_ma','250'),
      ('b00586_r4_c3',r'$30\%\, T_B^*$','RS-485','output transition time printed maximum','table 2.4',{'R_LOAD_ohm':'54','C_LOAD_pf':'54'},'bit_time_ratio','0.3'),
      ('b00586_r6_c3','±200 mV','RS-485','input sensitivity printed maximum','table 2.4',{'VCM_range_v':'-7..12'},'bipolar_voltage_v','0.2')]:
        add(i,raw,entity,attr,scope,ctx,dim,val,'reported',note='Chỉ kiểm chứng ký hiệu và cột in; không suy ra miền liên tục, cực trị đạt được hay điện áp logic.')
    # Bảng 2.5/2.6/2.7: localized review; do NOT remove the MBP page warnings.
    for ri,(raw,attr,dim,val) in enumerate([
      ('Đồng bộ','transmission mode','literal','Đồng bộ'),
      ('Manchester code','encoding','literal','Manchester code'),
      ('31,25 kbit/s','bit rate','rate_kbit_s','31.25'),
      ('Hai đôi dây xoắn STP','cable description','literal','Hai đôi dây xoắn STP'),
      ('Tùy chọn, sử dụng đường dây tải dữ liệu','remote power','literal','Tùy chọn, sử dụng đường dây tải dữ liệu'),
      ('EEx ia/ib và EEx d/m/p/q','explosion protection','literal','EEx ia/ib và EEx d/m/p/q'),
      ('Đường thẳng, cây, hình sao hoặc phối hợp','topology','literal','Đường thẳng, cây, hình sao hoặc phối hợp')],1):
        add(f'b00634_r{ri}_c1',raw,'MBP','printed '+attr,'table 2.5',{},dim,val,'reported')
    for attr,val in [('segment station limit','32'),('network station limit','126')]:
        add('b00634_r8_c1','Tối đa 32 trong một đoạn, tổng cộng tối đa 126','MBP','printed '+attr,'table 2.5',{},'count',val,'reported',note='Giới hạn in, không đảm bảo số trạm thực tế khi thiếu nguồn.')
    add('b00634_r9_c1','Tối đa 4 bộ lặp','MBP','printed repeater limit','table 2.5',{},'count','4','reported')
    for ri,(safety,v,current,power,n) in enumerate([('EEx ia/ib IIC','13,5','110','1,8','9'),('EEx ib IIC','13,5','110','1,8','9'),('EEx ib IIB','13,5','250','4,2','22'),('Không','24','500','12','32')],1):
        typ=['I','II','III','IV'][ri-1]
        for ci,(raw,attr,dim,val) in enumerate([(safety,'intrinsic safety marking','literal',safety),(v+' V','supply voltage','voltage_v',v),(current+' mA','current limit','current_ma',current),(power+' W','printed power','power_w',power),(n,'printed station count','count',n)],1):
            add(f'b00637_r{ri}_c{ci}',raw,'IEC 1158-2',attr,'table 2.6',{'supply_type':typ,'station_current_ma':'10'},dim,val,'reported',note='Điều kiện sách: 10 mA/trạm. Công suất là giá trị in, không tính lại U×I.')
    for ci,(typ,current,v,l08,l15) in enumerate([('I','110','13,5','900','1000'),('II','110','13,5','900','1500'),('III','250','13,5','400','500'),('IV','110','24','1900','1900'),('IV','250','24','1300','1900'),('IV','500','24','650','1900')],1):
        for ri,(attr,dim,val,extra) in enumerate([('supply voltage','voltage_v',v,{}),('total current limit','current_ma',current,{}),('cable length limit','distance_m',l08,{'area_mm2':'0.8'}),('cable length limit','distance_m',l15,{'area_mm2':'1.5'})],1):
            add(f'b00640_r{ri}_c{ci}',val,'IEC 1158-2',attr,'table 2.7',{'supply_type':typ,'total_current_ma':current}|extra,dim,val,'reported',note='Tra đúng cột kiểu nguồn VÀ dòng tổng, hàng tiết diện. Không nội suy; không suy ra từ riêng công suất.')
    # Re-reviewed textual bounds. Bounds do not prove endpoint attainability.
    for args in [
      ('rs485_ul',32,'RS-485','segment unit load','book multipoint',{'load_kind':'unit load'},'load_ul','32','bound','le','Không đồng nhất UL với số thiết bị.'),
      ('devnet_stations',64,'DeviceNet','network station count','book network',{},'count','64','bound','le','Toàn mạng, không phải đoạn.'),
      ('devnet_branch',6,'DeviceNet','drop line length','book trunk/drop',{},'distance_m','6','bound','lt','Dưới 6 m; không suy ra 6 m khả thi.'),
      ('interbus_rate',500,'INTERBUS','referenced bit rate','book twisted pair example',{'medium':'twisted pair RS-485'},'rate_kbit_s','500','reported','eq','Ngữ cảnh tốc độ của ví dụ; không khẳng định mọi môi trường.'),
      ('interbus_distance',400,'INTERBUS','device separation','book twisted pair example',{'medium':'twisted pair RS-485','rate_kbit_s':'500'},'distance_m','400','bound','le','Khoảng cách giữa hai thiết bị.'),
      ('interbus_total',13,'INTERBUS','network length','book twisted pair ring',{'medium':'twisted pair RS-485','rate_kbit_s':'500','repeaters':'each device'},'distance_m','13000','bound','le','Giới hạn tổng chiều dài khi từng thiết bị lặp tín hiệu.'),
      ('interbus_nodes',256,'INTERBUS','network station count','book network',{},'count','256','bound','le','Giới hạn mô tả sách.'),
      ('asi_nodes',31,'AS-i','slave count','book classic AS-i',{},'count','31','bound','le','Số trạm tớ, không phải số thiết bị.'),
      ('asi_rate',167,'AS-i','nominal rate','book classic AS-i',{},'rate_kbit_s','167','reported','eq','Tốc độ danh định làm tròn, không dùng như hằng số chính xác để suy ra thời gian bit.'),
      ('modbus_gap',3.5,'Modbus RTU','interframe silence','book RTU',{},'character_time_ratio','3.5','bound','ge','Hai biên khung có thể dùng chung khoảng lặng.'),
      ('ff_seg',32,'Foundation Fieldbus','segment station count','book segment without repeater',{'repeater':'none'},'count','32','bound','le','Còn phụ thuộc công suất nguồn, tiêu hao thiết bị và cáp; không đảm bảo đạt 32.')]:add(*args)
    # Explicit table/paragraph relations only; keep original semantic scope and conditions.
    for i,obj in [('edge_rule_029','mô hình producer/consumer'),('edge_rule_038','điểm-điểm và lặp tín hiệu từng thiết bị'),('edge_rule_039','256 trạm')]:
        r=records('relationships')[i];add(i,obj,r['subject'],r['predicate'],r['scope'],{'condition:'+str(j):v for j,v in enumerate(r['conditions'])},'literal',obj,'edge','eq','Direct positive relationship, no inverse/closure.','relationships')
    return {'source_pdf_sha256':SOURCE_HASH,'scope':'visual source review; no independent human review; advisory only','entries':out}
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--pdf',type=Path,required=True);a=p.parse_args();assert hashlib.sha256(a.pdf.read_bytes()).hexdigest()==SOURCE_HASH
    data=build();(HERE/'review_manifest.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(len(data['entries']))
