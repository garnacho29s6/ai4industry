# AI4Industry v2.26 — BTC6 Robust Format · Astral UI

**Full source overlay + deployment kit — candidate BTC6.** Gộp FINAL RC5.2 Hotfix 1 với BTC6, bao gồm parser clipboard chính thức, client text-only tự gửi và hiệu ứng Astral toàn màn hình. Không thay model, checkpoint, RAG, solver hay mode inference của bản thi. Bản FINAL đã phát hành là phương án rollback; BTC6 chưa được kiểm thử trên GPU thật.

## 1. Deploy qua GitHub Actions (khuyến nghị)

1. Giải nén ZIP vào một thư mục trống. Đưa toàn bộ nội dung ở cấp có `README.md` lên repository build của bạn, **kể cả `.github/`, `.gitignore`, `.gitattributes` và `.dockerignore`**. Không trộn thêm patch cũ. Không commit model weights, token hay secret.
2. Trong repository GitHub, kiểm tra hai Actions secrets `DOCKERHUB_USERNAME` và `DOCKERHUB_TOKEN` (token có quyền push vào `garnacho29s6/ai4industry`).
3. Mở **Actions → Build BTC6 robust clipboard candidate → Run workflow**. Để `publish_candidate` tắt nếu chỉ muốn kiểm tra build; bật nếu muốn push candidate để thử GPU.
4. Workflow kiểm tra hash, build lớp input mới trên digest FINAL đã phát hành, chạy native CPU parser/CALC gate và kiểm tra offline assets. Khi bật publish, workflow push **chỉ** tag `garnacho29s6/ai4industry:v226-final-btc6`, kiểm tra manifest theo digest không dùng đăng nhập, rồi tạo artifact **`btc6-pull-only-compose`**.
5. Tải artifact gồm `docker-compose.btc6.pull.yml`, `btc6-image-digest.txt` và manifest registry. Compose chỉ có một service, không có `build:`; digest lấy từ lần push thực, không dùng tag `latest`.

**Chưa có digest BTC6 trước khi workflow push thành công.** Không thay compose đã nộp cho BTC đến khi GPU smoke pass và BTC cho phép cập nhật.

## 2. Build và chạy trực tiếp trên Linux NVIDIA

Yêu cầu Docker Engine, Compose v2, Buildx, NVIDIA Container Toolkit và GPU. Build cần Internet để pull parent image; runtime kế thừa model, FTReady và offline assets từ parent:

`garnacho29s6/ai4industry@sha256:5439432961cc91a853ea9ead034eed9496b5d523d1ce1fac2f64af07753b8ef8`

Trong thư mục source:

```bash
python3 deploy_final/verify_frozen_source.py
python3 deploy_final/verify_final.py
# Build đúng Dockerfile.btc, không rebuild toàn bộ model/dependencies.
docker compose build
docker compose up -d --no-build --pull never
docker compose logs -f ai4industry
```

Mở `http://localhost:9010/`. Mặc định compose local chỉ bind loopback và bật cả 4 mode `trial`, QA off, 1 GPU, shm 2 GB. Để dùng profile khác một cách chủ động, dùng `docker compose --env-file deploy_final/profile.shadow.env up -d --no-build --pull never --force-recreate` (hoặc `profile.rollback.env`). Không dùng shadow để đánh giá Fast Path của trial.

Nếu deploy bằng artifact pull-only đã được tạo từ workflow:

```bash
docker compose -f docker-compose.btc6.pull.yml pull
docker compose -f docker-compose.btc6.pull.yml up -d --no-build --pull never
```

Pull-only compose sử dụng port `9010:8000` theo cấu hình BTC; chỉ chạy trên mạng tin cậy vì API không có auth. Nếu client ở máy khác và dùng local compose, ưu tiên SSH tunnel `ssh -L 9010:127.0.0.1:9010 user@server`.

## 3. Kiểm thử trước khi chốt image

Chờ Core READY, kiểm tra `http://localhost:9010/health/ready`. Sau đó:

```bash
python3 tests/btc_live_smoke.py --url http://127.0.0.1:9010
```

Smoke gồm 9 lượt inference (3 loại × 3 format) và các input malformed; yêu cầu giữ CALC Fast Path ở câu tính toán. Trên Colab/chroot dùng port 8000. Thử thêm thao tác copy/paste thực tế trên UI, cả câu đúng và sai. Đừng chạy đồng thời hai container nạp model trên một GPU.

Kiểm tra source không cần model (parser/API test cần fastapi/httpx; browser test cần Playwright/Chromium):

```bash
python3 tools/verify_source.py
python3 tests/test_btc6_formats.py
PYTHONPATH=overlay:image_app python3 tests/test_btc_input.py
node tests/check_ui_btc.js
python3 tests/test_btc_browser.py
```

Kiểm thử offline tùy chọn (dừng container đang chạy trước):

```bash
docker compose down
bash deploy_final/smoke_offline.sh trial
bash deploy_final/export_image.sh
```

Script export mặc định lưu `AI4Industry_BTC6_image.tar` cùng SHA256 và image ID. Chuyển TAR sang máy NVIDIA đích, kiểm tra SHA256 rồi `docker load -i AI4Industry_BTC6_image.tar`, chạy compose với `--no-build --pull never`. Có thể override `AI4I_IMAGE` cho script export/smoke.

## 4. Sử dụng client

Dán văn bản từ BTC (`Ctrl+V` / `Cmd+V`). Mặc định tự gửi; có thể tắt Auto solve. Hiệu ứng Astral hiển thị toàn màn hình, kết quả không chờ animation. Esc đóng hiệu ứng; dán câu tiếp theo sau khi hoàn thành. Không cần OCR. Không có nhãn loại câu thì mặc định một đáp án. BTC6 phân loại token trong metadata: đúng+sai → TF, nhiều → MA, 1/một → SC; không suy luận từ thân câu; từ chối nhãn mâu thuẫn hoặc ràng buộc số lượng chưa hỗ trợ. Câu đúng/sai không cần phương án, UI hiển thị ĐÚNG/SAI. Xem `README_BTC_INPUT.md` để biết các giới hạn parser.

## 5. Cấu trúc và provenance

- `image_app/`: API + client BTC6 Astral.
- `overlay/`: toàn bộ overlay FINAL và parser BTC6; không đổi phần inference so với BTC5.
- `deploy_final/Dockerfile.btc`: build mỏng từ digest FINAL. `deploy_final/Dockerfile` cũ giữ để truy vết, không phải đường build mặc định.
- `deploy_final/compose.yml` và `docker-compose.yml`: build BTC6 local; `render_btc_compose.py`: tạo pull-only compose từ digest thực.
- `tests/`, `tools/`: kiểm thử, kiểm toán và bằng chứng giáo trình. Không bake benchmark/test vào image mới.
- `docs/archive/README_FINAL_PARENT.md` và `deploy_final/release_record.json`: dữ liệu lịch sử bản FINAL, không phải kết quả benchmark BTC6.

ZIP này là source ứng dụng + overlay + deployment kit hoàn chỉnh, **không gồm model weights hoặc mã nguồn FTReady upstream độc lập**. Parent image chứa các dependency và weights cần thiết. Xem `docs/RUNTIME_SOURCE.md` và workflow export nếu cần source FTReady gốc. Chỉ phân phối dữ liệu/model có quyền sử dụng.

Không coi source checks, Chromium mock hoặc native CPU gate là chứng nhận GPU/accuracy. BTC6 là candidate; giữ digest FINAL cũ để rollback nếu có lỗi. Không ghi đè image hoặc compose đã nộp.
