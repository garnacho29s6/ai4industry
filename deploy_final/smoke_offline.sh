#!/usr/bin/env bash
# Test the built image with no network, using only a temporary container.
set -euo pipefail
cd "$(dirname "$0")/.."
profile=${1:-trial}
case "$profile" in shadow|trial|rollback) ;; *) echo 'Usage: bash deploy_final/smoke_offline.sh [shadow|trial|rollback]' >&2; exit 2;; esac
mode=$profile; [[ "$profile" != rollback ]] || mode=off
image=${AI4I_IMAGE:-garnacho29s6/ai4industry:v226-final-btc6}
docker image inspect "$image" >/dev/null
name="ai4i-btc6-offline-smoke-$$"
cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
docker run --pull never -d --name "$name" --gpus all --network none --shm-size 2g \
  -e AI4I_DEV34_MODE="$mode" -e AI4I_DEV40_MODE="$mode" -e AI4I_DEV51_COMPAT="$mode" -e AI4I_DEV52_MODE="$mode" \
  -e AI4I_DEV30_QA=off -e AI4I_DEV34_QA=off -e AI4I_DEV40_QA=off -e AI4I_DEV51_QA=off -e AI4I_DEV40_GC_QA=off -e AI4I_DEV40_GC_FREEZE=off \
  "$image" >/dev/null
# The client is piped into the ephemeral container; no test file is baked into the image.
set +e
docker exec -i "$name" python - --url http://127.0.0.1:8000 --out /tmp/final-offline-smoke.json < deploy_v226/smoke.py
status=$?
if [[ "$status" == 0 && "$profile" == trial ]]; then
  docker exec -i "$name" python - --url http://127.0.0.1:8000 < tests/btc_live_smoke.py
  status=$?
fi
set -e
mkdir -p validation
docker logs "$name" > "validation/offline-${profile}.log" 2>&1 || true
docker cp "$name:/tmp/final-offline-smoke.json" "validation/offline-${profile}.json" || true
exit "$status"
