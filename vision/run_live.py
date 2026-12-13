"""Live colour-dummy detection with overlay, or headless with printed detections.

    vision/.venv/bin/python vision/run_live.py --source 0            # laptop webcam, window
    vision/.venv/bin/python vision/run_live.py --source pi --headless # on the robot
    vision/.venv/bin/python vision/run_live.py --source clip.mp4 --save out.mp4
"""
import argparse
import math
import time
from pathlib import Path

import cv2

from colour_detector import ColourDetector, Tracker, draw, load_classes
from sources import open_source

COLOURS = Path(__file__).with_name("colours.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0")
    ap.add_argument("--colours", default=str(COLOURS))
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--save", help="write the annotated video here")
    ap.add_argument("--frames", type=int, default=0, help="stop after N frames (0 = run until the source ends)")
    args = ap.parse_args()

    classes = load_classes(args.colours)
    if not Path(args.colours).exists():
        print("No colours.json yet: using broad default colours. Run calibrate.py on the real dummies.")
    det, tracker, read = ColourDetector(classes), Tracker(), open_source(args.source)
    writer, n, t_proc, t0 = None, 0, 0.0, time.perf_counter()

    while (frame := read()) is not None:
        t = time.perf_counter()
        dets = det.detect(frame)
        tracks = tracker.update(dets, frame.shape[1])
        t_proc += time.perf_counter() - t
        n += 1

        if args.headless:
            for tr in tracks:
                if tr.missed == 0 and tr.persistence >= 0.6:
                    d = tr.last
                    rng = f"{d.range_m:.2f}" if d.range_m is not None else "?"
                    print(f"frame {n}: track {tr.tid} {d.colour}/{d.role} bearing {math.degrees(d.bearing_rad):+.1f} deg range {rng} m p={tr.persistence:.2f}")
        if not args.headless or args.save:
            view = draw(frame.copy(), dets, tracks)
            cv2.putText(view, f"{n / (time.perf_counter() - t0):.0f} fps, detect {1000 * t_proc / n:.1f} ms",
                        (10, view.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            if args.save:
                if writer is None:
                    writer = cv2.VideoWriter(args.save, cv2.VideoWriter_fourcc(*"mp4v"), 15, (view.shape[1], view.shape[0]))
                writer.write(view)
            if not args.headless:
                cv2.imshow("SHRAVAN colour detector", view)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
        if args.frames and n >= args.frames:
            break

    if writer:
        writer.release()
    if n:
        print(f"{n} frames, mean detection {1000 * t_proc / n:.2f} ms/frame")


if __name__ == "__main__":
    main()
