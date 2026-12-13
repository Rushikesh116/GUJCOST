"""Small, idempotent API addition for the local sparse-map exporter."""
from pathlib import Path

header = Path(__file__).resolve().parent / "ORB_SLAM3-native/include/System.h"
source = header.read_text()
if "bool SaveSparseMapPLY(" not in source:
    anchor = "    void Shutdown();"
    if source.count(anchor) != 1:
        raise SystemExit("Unexpected upstream System.h: inspect before patching")
    header.write_text(source.replace(anchor, anchor + "\n    // Local frontend: call after Shutdown(); exports largest sparse map.\n    bool SaveSparseMapPLY(const std::string& filename);"))

# Apple libc++ has no pre-C++11 TR1 headers. The standard equivalents are used
# throughout this build, including on g2o's non-MSVC code path.
g2o = header.parents[1] / "Thirdparty/g2o/g2o"
for path in g2o.rglob("*.h"):
    original = path.read_text()
    patched = original.replace("<tr1/unordered_map>", "<unordered_map>")
    patched = patched.replace("<tr1/memory>", "<memory>").replace("std::tr1::", "std::")
    if patched != original:
        path.write_text(patched)

for relative in ("Thirdparty/DBoW2/DBoW2/FORB.cpp", "src/ORBmatcher.cc"):
    path = header.parents[1] / relative
    original = path.read_text()
    patched = original.replace("<stdint-gcc.h>", "<cstdint>")
    if original != patched:
        path.write_text(patched)

# This is a generation counter (incremented and compared with an int), not a
# boolean. C++17 rejects the legacy bool increment.
loop_header = header.parent / "LoopClosing.h"
original = loop_header.read_text()
patched = original.replace("bool mnFullBAIdx;", "int mnFullBAIdx;")
if original != patched:
    loop_header.write_text(patched)
