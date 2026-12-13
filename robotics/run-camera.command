#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ "$#" -lt 1 ]; then
  echo "Usage: $0 /absolute/path/to/calibrated-camera.yaml [camera-index]"
  echo "Use calibration matching the camera's actual resolution."
  exit 2
fi
SETTINGS="$1"
OUTPUT="$ROOT/results/camera-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUTPUT"
cd "$OUTPUT"
"$ROOT/build/shravan_slam" "$ROOT/ORB_SLAM3-native/Vocabulary/ORBvoc.txt" \
  "$SETTINGS" "${2:-0}" "$OUTPUT" camera
python3 "$ROOT/view-map.py" "$OUTPUT"
