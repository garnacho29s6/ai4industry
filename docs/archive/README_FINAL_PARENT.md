> **BTC5 official clipboard candidate (not frozen):** See [README_BTC_INPUT.md](README_BTC_INPUT.md) for current changes and candidate build/test. The historical FINAL instructions and results below refer to the unmodified parent.

# AI4Industry — FINAL v2.26 RC5.2 Hotfix 1 · Precision Studio

**Source freeze: 15/12/2026.** Bản cuối đóng gói từ đúng Hotfix 1 đã PASS targeted GPU test. Không thay đổi code inference, adapter, checkpoint, Formula/Knowledge Bank hoặc frontend. Không tiếp tục tune theo benchmark.

## 1. Chạy final trên máy NVIDIA Linux amd64

Yêu cầu Docker Engine + Compose v2, NVIDIA Container Toolkit, GPU NVIDIA và quyền pull image nền. Build cần Internet; chạy image đã build không cần tải model/tài nguyên qua mạng. ZIP không chứa weights; kế thừa FTReady/Qwen3.5-4B + FT3 Epoch 2 từ base image cố định:
`garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0`.

Giải nén ZIP, mở terminal ở thư mục chứa file README này:

```bash
python3 deploy_final/verify_frozen_source.py
python3 tools/verify_source.py
python3 deploy_final/verify_final.py
docker compose build
```

Mặc định an toàn (shadow; Planner mới ghi log, không thay đáp án):

```bash
docker compose --env-file deploy_final/profile.shadow.env up -d --no-build --pull never
```

Để sử dụng Fast Path đã kiểm thử mục tiêu, chọn **trial có guard** một cách tường minh:

```bash
docker compose --env-file deploy_final/profile.trial.env up -d --no-build --pull never --force-recreate
```

Mở `http://localhost:9010/`. Chờ `/health/ready` trả `ready: true`, `profile: v215_balanced`, `checkpoint_budget_pass: true`. Xem logs `docker compose logs -f ai4industry`. Cổng mặc định chỉ bind localhost; nếu browser ở máy khác, dùng SSH tunnel `ssh -L 9010:127.0.0.1:9010 user@server` hoặc cấu hình `AI4I_BIND_ADDRESS` trên mạng tin cậy. Không public API chưa có auth.

Smoke nhẹ: `python3 deploy_v226/smoke.py --out validation-smoke.json` (4 câu tổng hợp và static assets). Dừng bằng `docker compose down`. Không cần fine-tune, thêm model, Colab benchmark hoặc QA Pack để chạy app.

## 2. Chạy offline / chuyển image sang A30

Sau build, dừng container Compose trước khi chạy smoke offline để tránh nạp hai model cùng lúc:

```bash
docker compose down
bash deploy_final/smoke_offline.sh trial
bash deploy_final/export_image.sh
```

Smoke offline tạo container tạm `--network none`, kiểm tra readiness, API, assets OCR và 4 câu smoke. Kết quả nằm trong `validation/` (không đóng vào runtime). Script export tạo Docker image TAR, SHA256 và image ID; cần đủ dung lượng đĩa cho weights. Chuyển ba file cùng source ZIP tới máy đích. Tại máy đích:

```bash
sha256sum -c AI4Industry_FINAL_RC52_Hotfix1_image.tar.sha256
docker load -i AI4Industry_FINAL_RC52_Hotfix1_image.tar
docker image inspect ai4industry:final-rc52-hotfix1 --format '{{.Id}}'
# Đối chiếu với nội dung file .tar.image-id trước khi chạy.
docker compose --env-file deploy_final/profile.trial.env up -d --no-build --pull never
```

Chạy offline smoke và thử OCR dán ảnh thật trên trình duyệt ở máy đích trước khi sử dụng. Smoke static assets không phải kiểm chứng OCR end-to-end. Môi trường Compose bình thường có network để phục vụ browser; `HF_*_OFFLINE`/`TRANSFORMERS_OFFLINE` không phải firewall. Nếu yêu cầu cách ly, ngắt Internet host/mạng dự thi; smoke `--network none` kiểm tra runtime không phụ thuộc Internet.

## 3. Rollback / policy

```bash
docker compose --env-file deploy_final/profile.shadow.env up -d --no-build --pull never --force-recreate
# Hoặc tắt các Planner bổ sung, giữ fallback FTReady guard:
docker compose --env-file deploy_final/profile.rollback.env up -d --no-build --pull never --force-recreate
```

Cả ba profile đều tắt QA endpoints và QA GC freeze. Trial dùng các gate đã kiểm thử mục tiêu nhưng không đồng nghĩa đã được chứng nhận full benchmark hoặc A30; production mặc định shadow do chưa xác nhận full non-regression. QA T4 có GC preflight/freeze; production không áp dụng tối ưu QA này, latency có thể khác. Không đổi `latest`, không push registry tự động. Không sử dụng workflow DEV2.1.1 lịch sử để build final (đã lưu trong `docs/archive/`).

## 4. Kết quả đóng băng

- DEV5 full live: 169/170 ExamSim, 81/100 HardBench, 29/30 SampleLike (279/300).
- Hotfix 1 targeted live GPU T4: 8 request; 6/6 Fast Path đúng (5 CALC, 1 Vision canary); 3/3 lỗi mục tiêu được sửa; 2/2 đối chứng giữ đúng, còn 2 câu sai. Exit 0, targeted gate PASS; release promotion false.
- Tổng hợp lịch sử + 3 rescue: 169/170, 83/100, 30/30 = 282/300 (94%). Không phải benchmark live toàn bộ của Hotfix 1 hoặc independent holdout; không đảm bảo không regression ở mọi câu.
- Ngân sách server 4,812,850,752 / 7B; không tính OCR client. Peak PyTorch allocated 4.03 GiB, reserved 4.63 GiB trên T4. Không chứng nhận A30. Docker build/export thực tế cần chạy trên máy có Docker/GPU.

## 5. Cấu trúc

- `image_app/`: FastAPI service + UI hai cột, OCR local, Math Assist, loading và kết quả. Entry point `dev51_service:app`.
- `overlay/`: parser, guard, Formula Graph, Knowledge Bank, Text/Visual/Calc Planner; runtime source được giữ nguyên so với ZIP GPU đã PASS.
- `deploy_final/`: Dockerfile pinned, Compose, profiles, checksum, offline smoke và image export.
- `tests/`, `tools/`, `docs/`: contracts, bằng chứng giáo trình, tài liệu thử nghiệm; benchmark/gold không được copy vào runtime image.
- `docs/RUNTIME_SOURCE.md`: tùy chọn xuất source FTReady gốc từ base image. Đây là **full source overlay + UI + deployment kit**, không phải toàn bộ training code/weights độc lập với base. Nếu BTC yêu cầu mã nguồn FTReady gốc hoặc training reproducibility, thực hiện export từ base và cung cấp artifact training chính xác từ chủ dự án. Chỉ phân phối dữ liệu/model có quyền sử dụng.

Chi tiết nguồn freeze và kết quả: `deploy_final/release_record.json`. README lịch sử vẫn được giữ để truy vết, không dùng làm hướng dẫn deploy final.
