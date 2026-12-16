# Thực nghiệm DEV1.4 và DEV2.1

Nguồn: file summary từ hai archive kết quả GPU `v226-dev1-4-guard-3098412833af-guard-results.zip` và `v226-dev2-1-395729f769f3-results.zip`. Bản sao summary nằm trong `docs/evidence/`. Đây là developer suites, không phải holdout độc lập.

| Cấu hình | Tập | Đúng | P50 (s) | P95 (s) |
|---|---|---:|---:|---:|
| DEV1.3 Off (baseline replay) | 22 | 20/22 | — | — |
| DEV1.4 Guard | 22 | 22/22 | 0.0349 | 5.5403 |
| DEV2.1 Control | 12 TEXT | 11/12 | 6.0998 | 9.4307 |
| DEV2.1 Legacy Assist | 12 TEXT | 11/12 | 6.0395 | 9.8092 |
| DEV2.1 Contrastive Assist | 12 TEXT | 11/12 | 7.1053 | 9.6021 |
| DEV2.1 Assist regression | 22 | 22/22 | 0.0307 | 5.4376 |

Guarded CALC cứu hai câu đã biết (`end-to-end`, `scope`), không regression trong bộ 22. Tám câu CALC diagnostic kích hoạt guard. So sánh latency qua các phiên GPU khác nhau không được coi là controlled speedup. TEXT Assist không cứu được câu nào so với Control, nên release mặc định tắt. Bộ 22 regression ở DEV2.1 chạy Assist, không phải một phép đo mới độc lập của Control. Các chế độ TEXT chỉ so sánh trực tiếp nếu GPU session không đổi. Không dùng số liệu này để khẳng định accuracy tổng quát trên đề thi.

Source bundle chỉ thêm tài liệu và công cụ kiểm tra/xuất source; không thay đổi inference. Docker candidate phải publish và smoke test trên NVIDIA host trước khi promote latest.
