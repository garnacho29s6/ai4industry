#!/usr/bin/env bash
set -euo pipefail
# Usage: bash start_v215.sh /absolute/FTReady /absolute/epoch_2 [profile] [extra args...]
ROOT=$(realpath "${1:?FTReady directory required}"); ADAPTER=$(realpath "${2:?adapter directory required}"); shift 2
MODE=${1:-v215_accuracy}; if (($#)); then shift; fi
OVERLAY=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PYTHONPATH="$ROOT:$OVERLAY"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false
PYTHON=${AI4I_PYTHON:-python3}
cd "$ROOT"
exec "$PYTHON" -u "$OVERLAY/competition_v215.py" --adapter "$ADAPTER" --mode "$MODE" --audit-out "$ROOT/logs/v215_ready.json" --log "$ROOT/logs/v215_session.jsonl" "$@"
