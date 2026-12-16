# FTReady source recovery (optional)

Bộ source này đã có mã ứng dụng và toàn bộ overlay có trong các ZIP đầu vào, nhưng chưa có package `ai4industry` gốc của FTReady. Release build sử dụng image nền đã khóa digest nên vẫn có đường build tái lập từ dependency này.

Để bổ sung phần source còn thiếu, dùng workflow thủ công **Export pinned FTReady source** trong repository mới. Workflow chỉ pull image nền, kiểm tra manifest và xuất các file mã nguồn có hash khớp thành artifact `ftready-source`; không push image, không sửa tag, không chạy GPU. Nếu base image không public, cần thiết lập quyền pull được BTC/chủ dự án cho phép; workflow này không tự đăng nhập registry. Kết quả chưa được chạy hoặc xác minh thực tế trong môi trường chuẩn bị ZIP.

Hoặc trên máy có Docker:

```bash
BASE='garnacho29s6/ai4industry@sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0'
docker pull "$BASE"
docker run --rm -i --network none --entrypoint python "$BASE" - < tools/export_ftready_source.py > ftready_source.zip
python3 -m zipfile -t ftready_source.zip
mkdir -p external/ftready_source
python3 -m zipfile -e ftready_source.zip external/ftready_source
```

Xem `source_export_manifest.json` và kiểm tra nội dung, quyền phân phối, thông tin cá nhân/secrets trước khi commit thư mục `external/ftready_source`. Công cụ chỉ xuất source có tên trong signed manifest, loại bỏ models/indexes, training, benchmark, tests, data và các tài nguyên không phải source; không xuất weights/adapter hay credentials. Source thực tế có thể phụ thuộc thêm tài nguyên chưa được xuất. `runtime/release_manifest.json` được giữ làm tham chiếu; bản export này **không** phải FTReady hoàn chỉnh để đưa thẳng vào `deploy/build.sh`.

Để build từ đầu thay vì từ base image, cần nguyên bản FTReady có manifest SHA-256 `f16b2546d0ae042f66c7feebad3752f13d4d12570355afc1715ea8da26687e23`, toàn bộ tài nguyên local, adapter FT3 E2 SHA-256 `995d176cd7c6e04fabb8b49c77d76a02d5bb29d735553b7b318a9cb1b2f485cf` cùng metadata/config khớp. `overlay/release_v215.py` kiểm tra các điều kiện này. Script deploy lịch sử chưa được xác nhận build toàn bộ v226 từ FTReady; dùng workflow build trên base digest cho bản nộp hiện tại.
