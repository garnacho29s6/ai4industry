# AI4Industry — Full-book Knowledge Coverage Reviewed v2.0 Handoff

## 1. Mục đích và phạm vi

Gói độc lập để nhánh phát triển chính tích hợp vào core hiện tại, giữ nguyên Qwen + FT3 Epoch 2, TII, RAG, prompt, KB và baseline. Không phải runtime release, không tự động ghi đè đáp án. Nguồn duy nhất: giáo trình Hoàng Minh Sơn, *Mạng truyền thông công nghiệp*, lần in 3 (2006) — PDF 271 trang, SHA256 `2444f815d5a2eb1c6835d25d1c4a2a804261f146bb38c9b7ff45f3d7a3dae627`. PDF page đánh số từ 1; trang in = PDF − 15 trong phần nội dung và thuật ngữ. Dữ liệu phiên âm lấy từ KB của runtime TII2_OWCFix đã có trong cuộc trò chuyện; không có source v215/v225 mới nhất để so diff. Không đọc benchmark/holdout hoặc huấn luyện.

**Phạm vi bản Reviewed v2.0:** toàn bộ 271 trang, 254 trang nội dung có block, 25/25 block công thức riêng ánh xạ registry; 239 ứng viên, 261 span ký hiệu toán học trong KB, sổ kiểm kê 1.630 block. 54 bảng/khung với 1.660 ô có nhật ký từng ô, trong đó 650 ô số/ký hiệu được nhập lại từ ảnh nguồn và đối chiếu độc lập, khớp 650/650 sau chuẩn hóa trình bày. 59 chỉnh sửa giá trị/biểu diễn so với bản trước. 1.010 ô còn lại không có phiên âm độc lập lần hai; có dữ liệu, ảnh nguồn và mức review. 82 mục registry chạy được, gồm tra cứu đa thức và công thức có điều kiện. Không khẳng định đã phát hiện mọi công thức ẩn chưa OCR hoặc đã giải mọi raw question.

## 2. Nội dung gói

| Tệp | Mục đích |
|---|---|
| `coverage_report.json`, `page_inventory.json` | Kiểm kê trang, ID và checksum |
| `formula_inventory.json` | 239 block ứng viên, không phải 239 công thức độc lập |
| `formula_registry.json` | 82 mục có thao tác tham chiếu được kiểm thử; gồm tra cứu đa thức và tính toán có điều kiện; không bật auto-answer |
| `formula_engine.py` | Python thuần, số hữu tỉ cho phép tính có thể chính xác, kiểm tra đơn vị |
| `formula_graph_plans.json` | 8 kế hoạch liên kết công thức, chưa phải graph executor |
| `table_inventory.json` | 54 block dạng bảng/khung; 23 bảng đánh số; giữ ô trống, ±, đơn vị, tiêu đề trùng |
| `fact_bank.json` | 161 record có entity/attribute/value/qualifier/conditions/source; trạng thái review riêng |
| `fact_candidates.jsonl` | 842 block ứng viên tri thức, không phải facts nguyên tử đã duyệt |
| `rule_bank.json` | Các quy tắc đã cấu trúc sơ bộ, vẫn là evidence-only |
| `rule_inventory.jsonl` | 610 block ứng viên quy tắc |
| `diagram_inventory.json` | 187 asset ngữ nghĩa gồm 125 hình chính và 62 asset phụ; có semantic sections và path/hash gốc |
| `protocol_bank.json` | 18 index mục chủ đề, gồm 8 giao thức chương 4 |
| `source_blocks.jsonl` | Bản ghi tham chiếu của 1.630 block KB, không phải index thay thế |
| `knowledge_api.py` | Tra cứu chỉ đọc theo ID/toạ độ hoặc entity/attribute chính xác |
| `inventory_index.csv` | Danh sách để nhánh chính lọc và review |
| `review_issues.json` | Các điểm không được tự động giải khi chưa kiểm chứng |
| `test_coverage.py`, `validation.json` | Kiểm định CPU, không phải accuracy LLM |
| `manifest.json` | SHA256 từng file trong gói |

## 3. Contract tích hợp (bắt buộc)

1. Giữ nguyên raw input, parser, TII và normalization hiện có. Không thay đổi ký hiệu câu hỏi, không chuyển decimal mơ hồ, không dùng ID benchmark hay gold. Nạp bank bằng đường dẫn riêng; kiểm tra source PDF hash và đối chiếu block/asset ID với KB của nhánh chính. Nếu ID không trùng, ánh xạ theo trang/heading/source text, không đoán.
2. Ban đầu bật `knowledge_coverage=shadow`. Log `candidate_id`, `source`, `required_slots`, `slot_spans`, `typed_inputs`, `conditions`, `result`, `reject_reason`, `latency_ms`. Không thay câu trả lời baseline. Mọi record có `automatic_answer_allowed=false` theo mặc định.
3. Chỉ chạy formula khi mục tiêu của đề, vai trò mỗi dữ kiện, đơn vị, phạm vi giao thức và mọi điều kiện đã được xác định rõ. Nếu thiếu/extra slot, sai đơn vị, nhiều cách hiểu, nhiều công thức khả dĩ hoặc nguồn chưa review: abstain và giữ RAG baseline. Không dùng số từ phương án làm dữ kiện giải trước rồi tìm đáp án trùng. `formula_engine.run` là reference implementation, nhận tham số đã gắn nghĩa; **không** nhận raw input, không tự route, không tự chọn đáp án.
4. Với bảng, yêu cầu đối tượng + thuộc tính + điều kiện + qualifier chính xác. Truy vấn theo toạ độ ô để giữ provenance; không nội suy tốc độ/chiều dài nếu không có quy tắc. Không quy đổi ô trống thành 0. Dùng số thứ tự cột cho bảng 2.7 có lặp Kiểu IV. Không ghép giá trị min/max của hai chuẩn hoặc hai điều kiện khác nhau. Xem cell_status, independent_comparison và review_notes; đối với ô không có phiên âm thứ hai, cần rà thêm trước khi coi là ground truth. Không dùng ô printed_conflict/scan_glyph_uncertain tự động.
5. Mức `evidence_only`: cung cấp bằng chứng ngắn, nguồn rõ ràng nếu router đã xác nhận liên quan. Không ép Vision cho mọi câu. Hình phụ thuộc vị trí hình học, chiều mũi tên, dạng sóng, biểu đồ phải kiểm tra asset gốc. Các semantic sections lấy từ KB cũ, không độc lập xác nhận mọi quan hệ.
6. Mức `verified_solver`: chỉ bật riêng từng ID công thức đã review điều kiện/đơn vị, có stress tests độc lập và chạy ablation end-to-end không regression. Kết quả tính phải khớp đúng một đáp án với chính sách làm tròn có căn cứ. Nếu nhiều đáp án cùng khớp, không tự chọn. Multi-answer cần đánh giá toàn bộ A–Z và giữ cardinality; chưa đủ bằng chứng không tương đương false. Giữ output contract hiện có.
7. Không sử dụng nội dung hay đáp án của ExamSim170, Official10, HardBench100, holdout để hardcode ngân hàng hoặc huấn luyện. Bộ diagnostic có thể dùng đánh giá regression theo quy trình tách biệt; holdout giữ kín. Không chốt release dựa vào số lượng công thức hoặc test đơn vị.

## 4. Ví dụ gọi API (dữ kiện mới, không lấy benchmark)

```python
from formula_engine import run
from knowledge_api import table_cell, fact_evidence

r = run('frame_time', {'payload':[37,'byte'], 'overhead':[13,'byte'], 'rate':[500,'kbit/s']})
assert r['value'] == 0.0008  # s, 800 us
# Đây là bằng chứng số, không phải một đáp án A/B/C/D.
cell = table_cell('table_b00876', 1, 3)
# Tra giá trị theo toạ độ thực sự (0-based, hàng 0 chứa tiêu đề).
print(cell['raw_value'], cell['source'])
print(fact_evidence('RS-485', 'segment load limit'))
```

Kiểm định: `python -m unittest -v test_coverage test_api test_reviewed`. Không cần GPU hoặc dependency ngoài Python standard library.

## 5. Review quan trọng trước khi thi

- PDF 123: sách in `alpha >= arctan(n1/n2)`, khác biểu thức góc giới hạn Snell-law thông dụng. Giữ nguyên bản in. Hàm optical_critical_printed chỉ chạy khi acknowledge_printed_conflict=True. Hàm optical_critical_snell là cách tính vật lý riêng, được ghi nhãn ngoài công thức in. Không âm thầm thay thế. PDF 125, bảng 3.2: đường kính lõi/lớp bọc, ô trống của MMF hệ số dốc và ô gộp; không điền theo kiến thức ngoài.
- PDF 114–115, bảng 2.6–2.7: thông số công suất, dòng, số trạm khác điều kiện; không suy ra giá trị công suất trong bảng chỉ từ phép nhân U*I. Bảng 2.7 phân biệt Kiểu IV 110/250/500 mA, cỡ cáp 0,8/1,5 mm².
- PDF 79/81/244: CSMA/CD khác CSMA/CA; ràng buộc dấu > theo sách, hệ số vận tốc gần đúng và trễ lặp cần điều kiện.
- PDF 88–90, 181, 205, 244: CRC GF(2) không đồng nghĩa với CRC theo giao thức; cần tham số init/reflection/xorout/coverage/wire order xác thực. LRC Modbus ASCII là bù hai của tổng byte, không phải chia đa thức.
- PDF 222–226: AS-i 14 bit lời gọi, 7 bit trả lời, khoảng nghỉ 3–8 bit; ví dụ chu kỳ 25 bit/trao đổi không phải hằng số mọi tình huống.
- PDF 232–233: Foundation Fieldbus, giữ từng lớp FMS/FAS/DLL; cần xem hình trực tiếp khi tính khung vật lý. `ff_dll_bytes` chỉ tính đến DLL.
- PDF 243–246: Ethernet 64 byte MAC tối thiểu không gồm 7 byte preamble và 1 byte SFD; IFG tách riêng. Không áp CSMA/CD cổ điển cho full duplex; hiệu suất lý tưởng khác hiệu suất thực tế.

## 6. Thứ tự khuyến nghị cho nhánh chính

P0: đối chiếu hash và ID; sử dụng `frame_time`, `nyquist`, `shannon`, `lrc_modbus`, `parity_2d`, `crc_gf2` cùng các điều kiện guard; rà bảng kỹ thuật và slot extraction. P1: protocol-specific frame sizing, table lookup, rule/diagram evidence, graph composition. P2: ablation và shadow-to-guard promotion theo từng module, chỉ chốt cấu hình nếu có lợi trên diagnostic và không regression. Không tăng bừa Vision, không đổi model, không đưa cả bank vào một prompt.

## 7. Bản bổ sung và cách sử dụng an toàn

- `table_cell_audit.jsonl`: toàn bộ 1.660 tọa độ ô, nguồn, trạng thái, cờ đối chiếu độc lập.
- `table_numeric_reference.json`: 650 bản chép đối chiếu từ ảnh nguồn; phép so sánh chỉ bỏ whitespace, định dạng Markdown, thống nhất dấu trừ và ký tự micro.
- `table_corrections.json`: 59 thay đổi có old/new và lý do; bản chép KB gốc vẫn nguyên vẹn trong `source_blocks.jsonl`.
- `inline_math_inventory.json`: 261 span toán học, vị trí start/end trong block; `block_math_coverage.jsonl`: sổ 1.630 block. Không nhầm số span với số công thức độc lập.
- `evidence_pages/`: ảnh nguồn 140 trang liên quan trực tiếp đến registry, bảng, ứng viên; tất cả là PDF gốc, không sinh lại hình.
- Bảy mục cũ nay đều có thao tác tham chiếu: góc quang theo bản in (yêu cầu xác nhận xung đột), góc tiếp nhận theo giả định không khí, ba đa thức CRC, mã FT2 và xác suất BEB. Tính CRC wire bằng tham số do caller cung cấp; không suy diễn init/reflection/xorout. Kết quả đa thức là bit string, không phải checksum.
- Nguồn mâu thuẫn: DeviceNet nhóm 4 PDF 193, parity PDF 87, HDLC PDF 51, Foundation Fieldbus PDF 233, công thức quang PDF 123. Giữ nguyên nguồn và gắn cờ; không giải quyết bằng cách bịa thông tin. Giá trị tham chiếu tính được không có nghĩa được phép ghi đè đáp án.
- Chưa có graph executor/routing/slot extraction mới; 8 graph plans là hướng dẫn, không tuyên bố đã thực thi. Chưa tích hợp core, không benchmark, không GPU, không fine-tune. Không có bảo đảm tuyệt đối về lỗi OCR hoặc công thức chưa xuất hiện trong KB. Đây là gói bàn giao độc lập.
