# AI4Industry v224 — Reliability RC / Port 9010

Giữ nguyên FTReady đã pin, FT3 Epoch 2, v215_balanced, RAG, Vision Retrieval, KB/Formula Graph, Input Studio/OCR và Docker. Không có dữ liệu đề thi, key, hoặc cache đáp án trong production overlay.

## Thay đổi
- Header-First Type Lock trong scope từng request: `analyze_type` và `selection_bounds` dùng loại câu đã xác định từ header. MA 2..N; SC và TF nhị phân đúng một lựa chọn. TF nhiều phát biểu giữ dạng native. Không suy ra số lượng từ từ khóa trong thân câu; Quick Mode (kể cả ma2) vẫn theo hợp đồng FTReady cũ. Không xóa nội dung đề.
- TII vẫn chạy shadow cho format chính thức. Báo cả bất đồng thô và bất đồng sau chuẩn hóa header, không giả mạo agreement. TII advisory lỗi không chặn đề có cấu trúc đã xác minh. Quick/legacy vẫn Guard.
- Chỉ khôi phục đáp án tường minh khi tất cả ứng viên hợp lệ thống nhất; không tự đoán hoặc tự đảo True/False từ giải thích. Một retry có giới hạn khi cắt token, trong deadline gốc.
- Phép tính xác định từ dữ kiện đủ: CRC GF(2), thời gian truyền, ràng buộc thời gian bit, cộng các trường khung, điện áp chế độ chung đã có nguồn, bất đẳng thức CSMA/CD ghi rõ, chuyển đổi tuyến tính. Chỉ chọn phương án khớp duy nhất theo đơn vị; mơ hồ thì dùng Core gốc.
- API cô lập lỗi request, không khởi động lại model vì một câu lỗi; lỗi GPU nghiêm trọng làm readiness false. Benchmark ghi riêng parser/validation/system/model-invalid/model-wrong, giữ JSONL, resume cùng identity. Không chấm câu chưa inference là lỗi suy luận. Không trộn kết quả v223 với v224.

## Kiểm thử
`PYTHONPATH=overlay python overlay/test_reliability_v224.py` là fixture mô phỏng hợp đồng FTReady; có thể dùng biến `AI4I_TEST_BANK` trỏ đến JSONL riêng để kiểm tra 600 cấu trúc. `cd image_app && PYTHONPATH=../overlay python -m unittest test_text` kiểm tra API mock, bao gồm lỗi một request và request kế tiếp. Notebook Colab kiểm tra native validate thật trước GPU và chạy benchmark. Không có trọng số/FTReady thật trong môi trường đóng gói này. Chưa build/push Docker hoặc đo L40S; không coi RC là production đã được chứng nhận.

## Colab
Upload ZIP source v224 vào `MyDrive/AI4Industry/uploads/` và giữ Bank600, FTReady và adapter ZIP cũ. Notebook đọc từ Drive, reuse venv/runtime. `SUITE=full600` mặc định, `regression` kiểm tra nhanh các ca cũ và smoke10, `samplelike100` hoặc `smoke10` nếu cần. Mỗi suite có RUN_NAME riêng. Cùng phiên bản có thể resume; lỗi system đã lưu được thử lại ở lần chạy sau. Các lỗi phần cứng GPU nghiêm trọng không thể cam kết tiếp tục an toàn.

## Deploy
Dùng `deploy/build.sh`, `deploy/smoke.py`, `deploy/publish.sh` như trước; host port 9010. Image vẫn NF4-FP16 (precision chưa đổi); cần GPU/driver tương thích CUDA 13.0 và các assets OCR local. Không dùng dữ liệu audit hoặc benchmark trong Docker. Sau khi vượt gate thật, đo trên L40S và pull/test image sạch rồi nộp digest Compose.
