# Camera mapping on this Mac

Native Apple Silicon ORB-SLAM3 setup for SHRAVAN. It tracks a moving RGB camera
and reconstructs a **sparse landmark map**, rather than a dense surface mesh.
Monocular map coordinates have arbitrary scale; they are not calibrated metres.

## Start the demonstration

In Terminal:

```bash
cd /Users/rushikesh/Projects/GUJCOST
./robotics/run-demo.command
```

You can also double-click `run-demo.command` in Finder. Press Q or Escape to stop
the preview. The generated scene is a deterministic **synthetic software test**,
not a recorded room or an accuracy benchmark. For a headless run, append
`--headless`.

Each run creates its own folder under `results/` containing:

- `map.html`: self-contained 3D viewer; open in a browser, drag to rotate and scroll
  to zoom.
- `map.ply`: sparse landmarks from the largest reconstructed map.
- `keyframes.txt`: active-map keyframe poses in TUM format. If tracking resets into
  another map, this may differ from the largest map exported to PLY.
- `tracking.csv`: per-frame tracking state, number of valid landmarks and tracking
  computation time. State 2 means normal tracking.

## Use a real camera

First calibrate **the camera you intend to use at the exact recording resolution**.
Use the upstream `ORB_SLAM3-native/Calibration_Tutorial.pdf`. The synthetic YAML
contains invented camera parameters for the generated scene and must not be used
as calibration for your Mac webcam, phone or robot camera. TUM example YAML files
also apply only to their original dataset cameras.

The calibration YAML should use ORB-SLAM3's `File.version: "1.0"` format, as shown
in `config/synthetic.yaml`, with your measured intrinsics/distortion, resolution,
frame rate and `Camera.RGB: 0` for OpenCV BGR input.

With a calibrated settings file:

```bash
./robotics/run-camera.command /absolute/path/to/camera.yaml 0
```

macOS may request camera permission for Terminal. The preview runs on the main
thread; the upstream Pangolin background viewer is disabled for macOS compatibility.

For a recorded video:

```bash
./robotics/run-video.sh /absolute/path/to/camera.yaml /absolute/path/to/video.mp4
```

Move the camera through the scene with overlapping views and sideways translation.
Use good light, avoid motion blur and start with a mostly stationary scene with
visible texture. A fixed laptop webcam looking at a stationary room cannot recover
multi-view geometry unless you move the laptop. A movable USB camera or recorded
phone video is often more convenient. Keep lens/zoom/resolution settings consistent
with calibration.

Tracking failure exits with code 3. A successful synthetic run does not establish
real-world accuracy, navigation reliability, or Raspberry Pi performance.

## Build and provenance

```bash
brew install cmake eigen@3 opencv@4 glew glfw boost
./robotics/build-mac.sh
```

OpenSSL 3 is also required and was already installed on this Mac. For large
Homebrew downloads that fail over HTTP/2, retry with
`HOMEBREW_CURLRC=/Users/rushikesh/Projects/GUJCOST/robotics/homebrew-curl.conf`.

- ORB-SLAM3: <https://github.com/UZ-SLAMLab/ORB_SLAM3>, commit
  `4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4`, GPLv3. Selected source directories
  and vocabulary are downloaded in the local sparse checkout.
- Pangolin: <https://github.com/stevenlovegrove/Pangolin>, tag `v0.6`, MIT.
- Eigen 3.4 and OpenCV 4 are selected explicitly to avoid newer incompatible
  interfaces. Homebrew may also install Eigen 5 for unrelated dependency needs.
- `native/CMakeLists.txt` supplies a local C++17 build using CMake targets and
  native dylibs. It avoids Linux `.so` paths in the upstream build.
- `prepare-source.py` adds one public map-export declaration to the downloaded
  ORB-SLAM3 header; the implementation is in `native/export_map.cc`. It waits for
  mapping threads to finish and exports only the largest map, since independent
  maps can have incompatible coordinate frames.
- The same script replaces obsolete TR1/GCC-only headers with standard C++
  equivalents and corrects a boolean generation counter to an integer for C++17.
- `build-mac.sh` installs Pangolin inside this folder's `local/` directory.
  Build directories, downloaded dependencies, datasets and results are ignored by
  Git. Your existing robot decision code and CAD files are unaffected.

## Verification on this Mac

The optimized ARM64 build completed successfully. A 180-frame, 640 × 480
synthetic scene ran through the macOS preview, tracked 163 frames, and exported
1,732 landmarks and 16 keyframes. Median per-frame tracking computation among
tracked frames was 11.6 ms. This excludes camera capture, startup, drawing, and
other overhead and is **not a real-world performance benchmark**.

The same generated scene encoded as an MP4 also passed the video frontend:
162 tracked frames and 1,730 exported landmarks. No physical camera or real-world
accuracy test has been performed; camera calibration is the next step.

Dependencies were installed through Homebrew, which also upgraded shared
libraries. Existing Node and vips installations required corresponding updates
after those library changes. An existing NumPy link conflict was left untouched;
this native C++ setup does not use Python NumPy or cv2.
