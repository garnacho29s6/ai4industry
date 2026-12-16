# DEV2.1.1 — TEXT retrieval hotfix (experimental candidate)

See [README_V226_DEV2_1_1.md](README_V226_DEV2_1_1.md) for new behavior and QA. Candidate tag `v226-dev2.1.1` is not published here. Historical DEV2.1 results below remain historical; root `latest` is unchanged.

# AI4Industry — v226 DEV2.1 | Submission Source

Mã nguồn ứng dụng dự thi AI4Industry 2026, hợp nhất từ v225 Source 9010, v225.2 Metadata Patch và v226 DEV2.1 Release Build Kit. Đây là bản source ứng dụng + lớp mở rộng + công cụ build có thể tái tạo release từ image nền đã khóa digest; **không phải bộ FTReady/FT3 hoàn chỉnh có thể build từ model gốc**. Không có model weights hay adapter weights trong ZIP. Không thay đổi logic inference của release DEV2.1.

## Bản triển khai

- Candidate thử nghiệm mới: `garnacho29s6/ai4industry:v226-dev2.1.1` (chỉ dùng sau khi đã publish; chưa qua GPU gate).
- Link cập nhật ổn định: `garnacho29s6/ai4industry:latest` (chỉ promote sau GPU smoke; tag này có thể đang trỏ bản cũ).
- Image nền khóa digest: `garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0`.
- Nền mô hình: Qwen3.5-4B + FT3 Epoch 2 + FTReady; profile `v215_balanced`, NF4-FP16, fixed512 theo cấu hình service kế thừa.
- Mặc định release: Guarded CALC bật; TEXT Assist và Neural Planner tắt; Vision gốc giữ nguyên. Server chạy offline sau khi tải image. Host port 9010.

## Cấu trúc repository

| Thư mục | Nội dung |
|---|---|
| `image_app/` | FastAPI service, Input Studio, trình chuẩn bị browser OCR và Dockerfile lịch sử v225 |
| `overlay/` | Router, parser, legacy solvers, reliability, knowledge và các lớp vá runtime |
| `overlay/fullbook/compiler/` | Symbolic CALC, IR, unit/constraint checks, graph, text evidence và planner thử nghiệm |
| `overlay/fullbook/v226/` | Knowledge v3.1, schemas, công thức, facts, quan hệ, bảng và diagram metadata |
| `tests/` | Unit tests, development fixtures, source evidence shards, kiểm tra UI và release |
| `deploy_v226/` | Compose, dependency locks, smoke client và hướng dẫn release hiện hành |
| `.github/workflows/build_v226_dev.yml` | Quy trình build/CPU QA/publish candidate đã dùng trong release |
| `tools/` | Kiểm tra archive source và công cụ xuất mã nguồn FTReady từ image nền |
| `docs/` | Kiến trúc, provenance, kết quả thực nghiệm và giới hạn tái lập |
| `deploy/` | Script build lịch sử v225; không phải đường build release v226 đã kiểm thử |

## Kiểm tra source trước khi build

Từ thư mục gốc repository, Python 3.11+; Node.js nếu muốn kiểm tra JavaScript:

```bash
python3 tools/verify_source.py
```

Script giải nén 140 ảnh bằng chứng từ ba ZIP trong `tests/`, kiểm tra toàn bộ 264 checksum production, cú pháp Python và (nếu có Node.js) UI static contract. Các ảnh giải nén không lưu trùng trong source archive; giữ nguyên ba ZIP để CI tái tạo. Các file fixture/đáp án nằm bên ngoài image runtime, không dùng để trả lời câu hỏi lúc thi. Kiểm tra này không thay thế CPU/GPU Gate trên image thật.

## Build đúng release hiện tại

Xem [deploy_v226/README_RELEASE.md](deploy_v226/README_RELEASE.md). Workflow hiện hành tạo patch từ source này, build trên image nền khóa digest, kiểm tra dependency, source, native CALC và CPU QA. Cần registry secrets phù hợp nếu publish. Workflow mặc định **không push**; chỉ chọn `publish_candidate` khi cần phát hành tag version. Không chạy lại cùng tag sau khi sửa mã nguồn. Repository `ai4industry-build` đang dùng để build có thể giữ nguyên; repository nộp source không cần chạy workflow build/publish lần nữa.

## Chạy image đã publish

Trên máy Linux amd64 có GPU NVIDIA, NVIDIA Container Toolkit và driver tương thích:

```bash
docker compose -f deploy_v226/docker-compose.candidate.yml pull
docker compose -f deploy_v226/docker-compose.candidate.yml up -d
python3 deploy_v226/smoke.py --cases deploy_v226/regression22.jsonl --out candidate-smoke.json
```

Sau khi release được kiểm thử và promote thành công, có thể dùng `docker-compose.yml` ở root (trỏ `latest`). Mở http://localhost:9010/ . Khi cập nhật image đang chạy, dùng `docker compose pull && docker compose up -d`. Không cần tải tài nguyên model qua mạng khi inference.

## FTReady, model và training

Runtime FTReady gốc, model snapshots/indexes, ảnh/mô tả gốc trong runtime, adapter FT3 Epoch 2 và bộ training chính xác chưa được cung cấp dưới dạng mã nguồn độc lập trong các ZIP đầu vào. Chúng là dependency kế thừa từ image nền. Không giả lập hoặc viết lại chúng dưới tên source gốc. Có thể lấy các file mã nguồn FTReady được ký manifest từ image nền bằng workflow tùy chọn **Export pinned FTReady source** hoặc theo [docs/RUNTIME_SOURCE.md](docs/RUNTIME_SOURCE.md). Xuất mã nguồn này không tái tạo model weights, dataset hoặc quy trình huấn luyện FT3. Nếu BTC yêu cầu full end-to-end training reproducibility, cần bổ sung các artifact chính xác từ chủ dự án.

## Kết quả và giới hạn

Xem [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md). DEV1.4 đạt 22/22 trên development replay (baseline 20/22), 8/8 CALC fast-path. DEV2.1 Control/Legacy/Contrastive đều đạt 11/12 trên bộ TEXT phát triển; Assist không tăng accuracy nên tắt mặc định. Không phải blind holdout, không đại diện cho điểm thi thực tế. Tình trạng publish/GPU smoke của candidate cần kiểm tra riêng.

Chỉ chia sẻ source, trích đoạn giáo trình, model và dữ liệu với BTC hoặc đối tượng được phép theo quyền sử dụng tương ứng. Không có giấy phép phân phối toàn bộ dự án được xác nhận trong archive; không tự gán license cho tài nguyên kế thừa. Không commit token, secrets, `.env`, model weights hoặc dữ liệu holdout riêng.
