# AI4Industry v2.26 — Final RC 5.1 / Precision Studio

## Chốt phạm vi
- Pinned FTReady base digest, Qwen3.5-4B + FT3 epoch 2, các solver/flags DEV5 không đổi. Không thêm model, không train lại, không dùng gold vào runtime.
- DEV5 thực tế: ExamSim169/170 (so với 165/170 lịch sử), HardBench81/100 (so với 83/100), FT4 29/30. 300 fallback, 0 Fast Path mới. Đây không phải full release gate PASS.
- DEV5.1 chỉ chuẩn hóa view nội bộ khi parser/TII native và validator đồng ý; giữ nguyên nội dung, labels, type và selection bounds. Explicit official input giữ nguyên. Mọi fallback nhận nguyên văn đúng một lần. Không mở rộng luật tri thức hay làm đặc biệt cho câu sai.
- UI Precision Studio: cùng bảng nhập hai cột, OCR local, CodeMirror, Math Assist, keyboard shortcuts và API `/api/text`. Loading + thông báo nhận kết quả/lỗi/stale. Không có fetch mock trong runtime. Không upload ảnh.
- Default production **shadow** cho cả TEXT, VISION và COMPAT; nền DEV5 giữ nguyên. Trial chỉ được bật chủ động sau đánh giá, không tự động promote. QA loopback-only và tắt mặc định. GC freeze chỉ trong QA isolated; không áp dụng mặc định tiến trình dài hạn.

## Một lượt kiểm tra cuối (Colab T4)
Upload Full Source ZIP và Final QA Pack vào `MyDrive/AI4Industry/uploads`, giữ hai ZIP ExamSim170 và HardBench100 cũ nguyên vẹn. Mở notebook Final RC51, chạy 3 cell. Cache thiếu sẽ tự pull pinned base; không xoá cache. QA Pack có FT4 runner và báo cáo DEV5 đã xác minh hash. Probe toàn bộ 300 input thực tế, chỉ gọi `/api/text` trên ứng viên đã qua gate. Các fallback tái sử dụng phản hồi DEV5 đã lưu; xác minh ID/hash/gold/format trước khi replay. Không báo mixed replay là full live accuracy/latency. Nếu không có ứng viên, có regression, bất kỳ đáp án Fast Path sai, parser bất hợp lệ, circuit breaker, hoặc chưa đạt mốc lịch sử: giữ shadow. Không cần sinh thêm benchmark hay tune dựa trên bộ này.

## Build và chạy giao diện + runtime (NVIDIA Linux x86_64)
Giải nén source, không đặt report/gold vào image. Lệnh build cần internet để lấy base digest và dependency pin. Chỉ runtime hoạt động offline (asset verifier trong build chạy network none). Không sửa tag `latest` tự động.
```
python tools/verify_source.py
python deploy_final/verify_final.py
docker compose -f deploy_final/compose.yml build
docker compose -f deploy_final/compose.yml up -d
```
Mở http://localhost:9010/ . Kiểm tra `/health/ready` trước khi gửi. Gói này là source build overlay trên pinned base, không chứa model weights. Trên A30 cần xác nhận NVIDIA runtime, VRAM, offline và OCR trước khi sử dụng thực tế. Không tự động push Docker Hub. Nếu không muốn bật planner shadow, đặt TEXT_MODE=off VISUAL_MODE=off COMPAT_MODE=off khi recreate container. Không đổi FTReady fallback. `trial` chỉ sau kiểm thử phù hợp; A30 chưa xác nhận và FreshHoldout60 chưa sử dụng.

## Rollback
Dùng compose trên với `TEXT_MODE=off VISUAL_MODE=off COMPAT_MODE=off docker compose -f deploy_final/compose.yml up -d --force-recreate`. Fallback vẫn là DEV5. Nếu cần rollback toàn bộ image, dùng digest/version đã kiểm chứng trước đó thay vì tag latest có thể thay đổi. Không thay đổi adapter.

## Giới hạn đã biết
Báo cáo DEV5 chỉ có hash input, hai benchmark ZIP lịch sử không có trong môi trường local; local chỉ đối chiếu đầy đủ FT4 30/30. CPU contracts dùng parser giả lập/binding tổng hợp; không xác nhận độ phủ native legacy. FT4 CPU synthetic: 0 ứng viên trên 30 câu. Docker chưa build/GPU chưa chạy bản 5.1. Không tuyên bố khắc phục HardBench81/100 hoặc đạt độ phủ mới. UI chạy browser test với phản hồi mock bên ngoài source production; OCR assets thực tế giữ nguyên từ pinned base, chưa chạy OCR end-to-end trong bản này. Không phải chứng nhận A30 hoặc release đã promote.
