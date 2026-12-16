# Kiến trúc và phạm vi release

```mermaid
flowchart TD
  Q[Text question / SC MA TF] --> P[Canonical parser]
  P --> R[Adaptive routing inherited from FTReady]
  R --> C[Legacy CALC and guarded v226 CALC]
  C -->|Verified result| A[Native answer validation]
  C -->|Unsupported or uncertain| F[FTReady neural fallback]
  R --> F
  F --> E[Existing text retrieval / relevant figure retrieval]
  E --> V[Qwen FT3 with retrieved evidence]
  V --> A
  A --> H[FastAPI response / Input Studio]
```

Input câu thi là văn bản; nếu câu đề cập đến hình, pipeline kế thừa tìm ảnh giáo trình dựa trên văn bản và dùng ảnh cùng mô tả đã chuẩn bị. Không phải hệ thống nhận ảnh tùy ý từ người dùng ở API thi. Input Studio có browser OCR để chuyển ảnh chụp thành text trước khi gửi API.

## Thành phần triển khai

- `image_app/service.py`: resident model, warmup, readiness, API và tích hợp shadow/assist. Response có `canonical_answer`, `route`, `method`, `solver_rule`, `image_assets`, thời gian và parser trace.
- `overlay/sample_parser.py`, `canonical_v2253.py`: chuẩn hóa đầu vào và khóa dạng câu.
- `overlay/v215_overlay.py`: hook vào inference kế thừa, dùng native CALC và kiểm tra độ tin cậy.
- `overlay/fullbook/compiler/guarded.py`: activation có điều kiện, không tự ghi đè khi chưa đủ bằng chứng.
- `overlay/fullbook/compiler/text_reasoning.py`, `text_semantic.py`: retrieval bằng chứng, typed claim/table, chế độ thử nghiệm; mặc định tắt trong release.
- `overlay/fullbook/compiler/planner.py`: planner thử nghiệm; mặc định tắt vì GPU diagnostics chưa chứng minh lợi ích.
- `overlay/fullbook/v226/`: kho tri thức có schema; không đồng nghĩa mọi mục đều có thể giải tự động.
- Runtime `ai4industry` gốc là dependency kế thừa. Không mô tả chi tiết nội bộ chưa được xuất như mã nguồn đã có.

## Hướng phát triển chưa nằm trong release

General natural-language claim compiler, guarded TEXT fast-path, compact neural planner và structured visual solver là kế hoạch phát triển, không phải tính năng đã được xác nhận hoạt động trong bản nộp.
