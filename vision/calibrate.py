"""Calibrate the colour model on the real dummies under the real lights (about a minute).

    vision/.venv/bin/python vision/calibrate.py --source 0 red green
    vision/.venv/bin/python vision/calibrate.py --source arena.jpg red --pod orange

First, freeze one or more frames of the arena with no dummies in view: the colour gates are
then tuned to let through as little of that background as possible (on the synthetic set this
cut false alarms on rubble about 4x; see synth/RESULTS.md).
For each colour name: point the camera at that dummy, press SPACE to freeze the frame,
drag a box tightly inside the coloured area, press ENTER. Repeat a colour to add samples
from another distance or angle (answer 'a' to add, ENTER to move on). Pods are calibrated
with --pod so the detector can tell an already-served victim (pod next to it).
Writes vision/colours.json, which run_live.py and the robot load by default.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

from colour_detector import ColourDetector, fit_class, load_classes, save_classes
from sources import open_source

OUT = Path(__file__).with_name("colours.json")


def grab(read, title):
    while True:
        frame = read()
        if frame is None:
            raise SystemExit("Source ended")
        view = frame.copy()
        cv2.putText(view, f"{title}: SPACE to freeze, Q to quit", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imshow("calibrate", view)
        k = cv2.waitKey(1) & 0xFF
        if k == ord(" "):
            return frame
        if k in (ord("q"), 27):
            raise SystemExit("Cancelled")


def sample(read, name):
    pixels = []
    while True:
        frame = grab(read, name)
        x, y, w, h = cv2.selectROI("calibrate", frame, showCrosshair=True)
        if w and h:
            pixels.append(frame[y:y + h, x:x + w].reshape(-1, 3))
        again = input(f"{name}: {sum(len(p) for p in pixels)} px. 'a' + ENTER to add another view, ENTER to finish: ")
        if again.strip().lower() != "a" and pixels:
            return np.concatenate(pixels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("colours", nargs="*", help="victim colour names, e.g. red green")
    ap.add_argument("--pod", nargs="*", default=[], help="pod colour names")
    ap.add_argument("--source", default="0")
    ap.add_argument("--keep", action="store_true", help="keep existing colours.json entries not recalibrated")
    ap.add_argument("--no-background", action="store_true", help="skip the empty-arena frames (not recommended)")
    args = ap.parse_args()
    read = open_source(args.source)

    background = None
    if not args.no_background:
        print("Background: point the camera at the arena/rubble with NO dummies and NO pods in view.")
        frames = []
        while True:
            frames.append(grab(read, "empty arena (no dummies)").reshape(-1, 3)[::5])
            if input(f"{len(frames)} background frame(s). 'a' + ENTER for another view, ENTER to continue: ").strip().lower() != "a":
                break
        background = np.concatenate(frames)

    classes = {c.name: c for c in load_classes(OUT)} if args.keep and OUT.exists() else {}
    for role, names in (("victim", args.colours), ("pod", args.pod)):
        for name in names:
            classes[name] = fit_class(name, sample(read, name), role=role, background_bgr=background)
            c = classes[name]
            print(f"  {name}: hue {c.hue_deg:.0f} +/- {c.max_sigma * c.hue_sigma_deg:.0f} deg, saturation >= {c.min_sat:.2f}, L {c.l_range[0]:.0f}-{c.l_range[1]:.0f}")
    if not classes:
        raise SystemExit("Name at least one colour")
    save_classes(list(classes.values()), OUT)
    print(f"Saved {len(classes)} colours to {OUT}")

    det = ColourDetector(list(classes.values()))
    print("Preview: check boxes appear only on the dummies. Q to close.")
    while (frame := read()) is not None:
        masks, _ = det.masks(frame)
        from colour_detector import draw
        cv2.imshow("calibrate", draw(frame, det.detect(frame)))
        cv2.imshow("mask (all colours)", np.maximum.reduce(list(masks.values())))
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break


if __name__ == "__main__":
    main()
