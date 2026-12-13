#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
PYTHON="$ROOT/lingbot-env314/bin/python"
WEIGHTS="$ROOT/lingbot-checkpoints/lingbot-map-fp16.safetensors"
if [ ! -f "$WEIGHTS" ]; then
  echo "The model download has not finished. Resume it with:"
  echo "python3 '$ROOT/download_lingbot.py'"
  exit 1
fi
if ! "$PYTHON" -c 'import mlx.core, cv2, numpy, viser, einops, tqdm' 2>/dev/null; then
  echo "The MLX environment is incomplete; see LINGBOT-SETUP.md."
  exit 1
fi
exec "$PYTHON" -u "$ROOT/lingbot_live.py" "$@"
