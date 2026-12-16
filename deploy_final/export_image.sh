#!/usr/bin/env bash
# Build first. Transfer the saved image and checksum to an offline NVIDIA Linux host.
set -euo pipefail
image=${AI4I_IMAGE:-garnacho29s6/ai4industry:v226-final-btc6}
out=${1:-AI4Industry_BTC6_image.tar}
if [[ -e "$out" || -e "$out.sha256" || -e "$out.image-id" ]]; then
  echo 'Output already exists; choose a new path.' >&2; exit 2
fi
docker image inspect "$image" --format '{{.Id}}' > "$out.image-id.tmp"
trap 'rm -f "$out.tmp" "$out.image-id.tmp" "$out.sha256.tmp"' EXIT
docker save -o "$out.tmp" "$image"
mv "$out.tmp" "$out"
mv "$out.image-id.tmp" "$out.image-id"
# Store the basename so the checksum remains verifiable after transfer.
(cd "$(dirname "$out")" && sha256sum "$(basename "$out")") > "$out.sha256.tmp"
mv "$out.sha256.tmp" "$out.sha256"
echo "Saved $out + SHA256 and image ID."
