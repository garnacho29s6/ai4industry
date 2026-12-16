#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p assets/core assets/lang
get(){ local url="$1" dest="$2"; if [ -s "$dest" ]; then echo "OK $dest"; return; fi; echo "Downloading $dest"; curl -fL --retry 2 --connect-timeout 20 "$url" -o "$dest.part" && mv "$dest.part" "$dest"; }
base=https://cdn.jsdelivr.net/npm/tesseract.js@6.0.1
get "$base/dist/tesseract.min.js" assets/tesseract.min.js
get "$base/dist/worker.min.js" assets/worker.min.js
get "$base/LICENSE.md" assets/tesseract-license.md || get "$base/LICENSE" assets/tesseract-license.md
core=https://cdn.jsdelivr.net/npm/tesseract.js-core@6.0.0
for suffix in '' '-lstm' '-simd' '-simd-lstm'; do
 get "$core/tesseract-core${suffix}.wasm.js" "assets/core/tesseract-core${suffix}.wasm.js"
 get "$core/tesseract-core${suffix}.wasm" "assets/core/tesseract-core${suffix}.wasm"
done
get "$core/LICENSE" assets/core/LICENSE
for lang in vie eng; do
 f="assets/lang/${lang}.traineddata.gz"
 if [ ! -s "$f" ]; then
  if ! get "https://tessdata.projectnaptha.com/4.0.0_fast/${lang}.traineddata.gz" "$f"; then
   get "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/${lang}.traineddata" "$f.raw"
   gzip -c "$f.raw" > "$f.part"; mv "$f.part" "$f"; rm "$f.raw"
  fi
 fi
 gzip -t "$f" || { echo "Invalid gzip $f. Delete it and run again."; exit 1; }
done
printf '\nDone. Run bash run.sh and test with Wi-Fi disabled.\n'
