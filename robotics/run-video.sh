#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  echo "Usage: $0 /absolute/path/to/calibrated-camera.yaml /absolute/path/to/video.mp4 [--headless]"
  exit 2
fi
SETTINGS="$1"
VIDEO="$2"
OUTPUT="$ROOT/results/video-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUTPUT"
cd "$OUTPUT"
"$ROOT/build/shravan_slam" "$ROOT/ORB_SLAM3-native/Vocabulary/ORBvoc.txt" \
  "$SETTINGS" "$VIDEO" "$OUTPUT" video "${@:3}"
python3 "$ROOT/view-map.py" "$OUTPUT"
