#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BREW_PREFIX="$(brew --prefix)"
python3 "$ROOT/prepare-source.py"
cmake -S "$ROOT/Pangolin-0.6" -B "$ROOT/build-pangolin" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_INSTALL_PREFIX="$ROOT/local" \
  -DCMAKE_PREFIX_PATH="$BREW_PREFIX;$BREW_PREFIX/opt/eigen@3" \
  -DEIGEN_INCLUDE_DIR="$BREW_PREFIX/opt/eigen@3/include/eigen3" \
  -DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF \
  -DBUILD_PANGOLIN_VIDEO=OFF -DBUILD_PANGOLIN_PYTHON=OFF \
  -DBUILD_PYPANGOLIN_MODULE=OFF -DBUILD_PANGOLIN_LIBOPENEXR=OFF
cmake --build "$ROOT/build-pangolin" --parallel 4
cmake --install "$ROOT/build-pangolin"
cmake -S "$ROOT/native" -B "$ROOT/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_PREFIX_PATH="$ROOT/local;$BREW_PREFIX/opt/eigen@3;$BREW_PREFIX/opt/opencv@4;$BREW_PREFIX/opt/openssl@3;$BREW_PREFIX" \
  -DEigen3_DIR="$BREW_PREFIX/opt/eigen@3/share/eigen3/cmake" \
  -DOpenCV_DIR="$BREW_PREFIX/opt/opencv@4/lib/cmake/opencv4" \
  -DOPENSSL_ROOT_DIR="$BREW_PREFIX/opt/openssl@3"
cmake --build "$ROOT/build" --parallel 4
