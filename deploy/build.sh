#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
if [ "$#" -ne 4 ]; then echo 'Usage: bash deploy/build.sh DOCKER_HUB_USER/ai4industry:v225-ft3e2 /path/FTReady /path/epoch_2 /path/new-context'; exit 2; fi
IMAGE=$1; RUNTIME=$2; ADAPTER=$3; CONTEXT=$4
PYTHON=${PYTHON:-python3}
command -v docker >/dev/null || { echo 'Docker is required on the build host'; exit 1; }
docker info >/dev/null
"$PYTHON" "$ROOT/image_app/render_compose.py" --image "$IMAGE" --port 9010 --out "$ROOT/deploy/docker-compose.local.yml"
bash "$ROOT/image_app/web/prepare_offline.sh"
PYTHONPATH="$ROOT/overlay:$ROOT/image_app${PYTHONPATH:+:$PYTHONPATH}" "$PYTHON" "$ROOT/image_app/stage_image.py" --runtime "$RUNTIME" --adapter "$ADAPTER" --out "$CONTEXT"
docker build --platform linux/amd64 -t "$IMAGE" "$CONTEXT"
docker image inspect "$IMAGE" --format 'Built {{.Os}}/{{.Architecture}} ({{.Size}} bytes)'
echo 'Build complete. Test on a compatible NVIDIA host before publishing.'
