# SHRAVAN colour-dummy detector

Finds colour-coded victim dummies with the Pi camera alone (no thermal camera). It is not a
neural network: per colour it learns a hue angle and a minimum saturation from a box you draw
on the real dummy. That makes it:

- **fast:** about 2–3 ms per 640 × 480 frame on a Mac for 4 colours (every frame is shrunk to
  320 px wide first). The Raspberry Pi has not been timed yet; expect several times slower,
  which is still well within the 10 Hz the mission needs.
- **light:** NumPy + OpenCV only, a JSON file of a few numbers, no training data or GPU.
- **easy to retune at the venue:** recalibrate in about a minute under the arena lights.

Hue and saturation (chroma / brightness in CIELAB) hardly change when a dummy is in shadow or
the lights are dimmer, so the dark side of a dummy is still found. The saturation gate rejects
brick, wood, skin and concrete, which can share a red/orange/yellow dummy's hue but are much
duller than paint.

## Setup

On a laptop (from the project root):

```bash
uv venv --python 3.12 vision/.venv && uv pip install --python vision/.venv/bin/python -r vision/requirements.txt
```

On the Pi (Raspberry Pi OS Bookworm), use the system packages so `picamera2` works:

```bash
sudo apt install -y python3-opencv python3-numpy python3-picamera2
```

## Use

1. **Calibrate on the real dummies, under the arena lights** (repeat at the venue):
   ```bash
   vision/.venv/bin/python vision/calibrate.py --source 0 red green --pod orange
   ```
   For each colour, press SPACE to freeze the frame, then drag a box inside the painted area
   and press ENTER. Type `a` to add another view (a different distance or the shadowed side),
   which makes the model more robust. This writes `vision/colours.json`. The preview after
   saving shows boxes and a mask; check nothing in the background lights up.
2. **Run live:**
   ```bash
   vision/.venv/bin/python vision/run_live.py --source 0                  # laptop webcam
   python3 vision/run_live.py --source pi --headless                      # on the robot
   vision/.venv/bin/python vision/run_live.py --source clip.mp4 --save annotated.mp4
   ```
3. **Test:**
   ```bash
   vision/.venv/bin/python -m unittest discover -s vision -v
   ```

Without `colours.json` it falls back to broad red, green, blue and yellow defaults. Those are
only for a first try.

## How it connects to the mission

```
camera -> ColourDetector.detect()  -> Detection(colour, bbox, bearing, range)
       -> Tracker.update()          -> Track(persistence over the last 10 frames)
       -> VictimBook.update(pose)   -> world-frame views; pods seen or dropped are remembered
       -> VictimBook.candidates()   -> shravan_decision.Candidate(signs={"colour"}, ...)
       -> shravan_decision.declare() / allocate_pods()
```

With colour as the only cue, a dummy is declared once it has been seen steadily (persistence
≥ 0.6) **from two robot positions at least 20 cm apart that agree on where it is** (colour
1.0 + parallax 0.8 = the 1.8 threshold). After 120 s the threshold relaxes so a pod is not
left unused. A dummy within 0.7 m of a pod is skipped as already served.

Range comes from where the bottom of the blob meets the floor, using the camera height
(0.28 m) and tilt (12° down) from the spec. **Measure the real mast height and tilt and put
them in `CameraGeometry`**: a 2° tilt error changes the range at 1 m by about 12%.

## Known limits (be honest with judges)

- Tested only on drawn synthetic scenes, not on photos of the real dummies or the arena.
  The first real test is: calibrate, then walk the camera past the dummies plus deliberate
  look-alikes (a red bag, brick, skin, an orange pod).
- **Pods must not share a hue with any dummy.** The fluorescent pods are detected as their own
  colour so served victims can be skipped. An orange pod sits about 23° of hue from red; keep
  at least that gap, or pick a pod colour far from every dummy colour.
- A red object that is not a dummy (a bag, a cone) **will** be detected. Size and shape
  filters reduce this but do not remove it. If the arena includes decoys, add a size check
  using the range, since a dummy has a known real size.
- Range assumes the dummy stands on flat floor; on top of rubble it reads too far.
- Very warm (tungsten) or very blue lighting shifts hues: recalibrate under the actual lights.

## Synthetic dataset (no real dummies needed)

`synth/generate.py` renders random arenas in MuJoCo from the mast camera's viewpoint: lying,
sitting, cylinder, box, cone and "coloured vest" dummies in 6 colours (dull to vivid), bricks,
concrete and wood, orange pods, coloured decoys, varied lights, and camera noise, blur and JPEG.
Every image has exact labels (boxes, YOLO txt, instance masks, distance, % visible).

```bash
vision/.venv/bin/python vision/synth/generate.py --n 800 --seed 1 --out vision/synth/data/test
vision/.venv/bin/python vision/synth/generate.py --n 60 --seed 9001 --out vision/synth/data/calib
vision/.venv/bin/python vision/synth/evaluate.py     # writes synth/RESULTS.md
```

The data (about 66 MB) is not committed; the same seeds regenerate it in under a minute.
What it taught us, single frame, before any multi-frame or parallax check (`synth/RESULTS.md`):

- Calibrating from dummy pixels **alone** finds 79% of dummies but raises about 3 false
  alarms per frame, mostly bricks and wood. Adding **empty-arena frames** to calibration
  (now the default in `calibrate.py`) cuts false alarms on rubble about 4×, at 64% recall.
- At similar false-alarm rates this detector finds more dummies than a calibrated HSV
  `inRange` (64% vs 60%, with 1.26 vs 1.89 false alarms per frame).
- Hardest cases: dummies with only a small coloured vest (27–40%), lying dummies at a
  distance, dummies under 25% visible, and dim light.
- Orange pods are detected as orange dummies (about 240 times in 800 frames). **The pods must be
  a colour no dummy uses.**
- Ranges have a median error of −3%, but the middle 80% spans −26% to +57% when the mast
  height and tilt are not measured.

Rendered scenes are cleaner and more uniform than real ones, so treat these as comparisons
between methods and conditions, not as arena accuracy.
