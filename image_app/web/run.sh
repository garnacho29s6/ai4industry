#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo 'Cần Python 3 để chạy preview local.'; exit 1; }
if [ ! -s assets/tesseract.min.js ]; then echo 'Chưa có OCR assets. Vẫn nhập text được. Muốn OCR: bash prepare_offline.sh'; fi
printf 'Mở http://127.0.0.1:8765/ (Ctrl+C để dừng)\n'
python3 -m http.server 8765 --bind 127.0.0.1
