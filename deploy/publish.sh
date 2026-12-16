#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ "$#" -eq 1 ] || { echo 'Usage: bash deploy/publish.sh DOCKER_HUB_USER/ai4industry:v225-ft3e2'; exit 2; }
IMAGE=$1; PYTHON=${PYTHON:-python3}
# Explicitly invoked by the owner after checking model/data redistribution permissions.
docker image inspect "$IMAGE" --format '{{.Os}}/{{.Architecture}}' | grep -qx linux/amd64
docker push "$IMAGE"
# Pin the pushed artifact by digest, not a mutable tag.
REPO=${IMAGE%:*}
DIGEST=$(docker image inspect "$IMAGE" --format '{{range .RepoDigests}}{{println .}}{{end}}' | awk -v prefix="$REPO@sha256:" 'index($0,prefix)==1 {print; exit}')
[ -n "$DIGEST" ] || { echo 'Cannot resolve pushed digest; no submission file created. Inspect Docker Hub and render manually.'; exit 1; }
ARGS=(--image "$DIGEST" --port 9010 --out "$ROOT/deploy/docker-compose.yml")
if [ -n "${AI4I_GPU_ID:-}" ]; then ARGS+=(--gpu "$AI4I_GPU_ID"); fi
"$PYTHON" "$ROOT/image_app/render_compose.py" "${ARGS[@]}"
echo "Submit: $ROOT/deploy/docker-compose.yml (after testing pull/start from a clean GPU host)"
