#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ ! -x "$ROOT/build/shravan_slam" ]; then
  echo "Build missing. Run robotics/build-mac.sh first."
  exit 1
fi
if [ ! -f "$ROOT/datasets/synthetic/rgb.txt" ]; then
  "$ROOT/build/make_demo" "$ROOT/datasets/synthetic"
fi
OUTPUT="$ROOT/results/demo-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUTPUT"
cd "$OUTPUT"
"$ROOT/build/shravan_slam" "$ROOT/ORB_SLAM3-native/Vocabulary/ORBvoc.txt" \
  "$ROOT/config/synthetic.yaml" "$ROOT/datasets/synthetic" "$OUTPUT" sequence "$@"
python3 "$ROOT/view-map.py" "$OUTPUT"
echo "Results saved in: $OUTPUT"
