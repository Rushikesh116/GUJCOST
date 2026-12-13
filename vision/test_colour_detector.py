"""Synthetic tests for the colour detector. Run from the project root:

    vision/.venv/bin/python -m unittest discover -s vision -v

These scenes are drawn, not photographed: they check the logic (shading, clutter, grey
rubble, flicker, geometry, hand-off) but not real camera colour, blur or arena lighting.
"""
import math
import sys
import time
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from colour_detector import (CameraGeometry, ColourDetector, Tracker, VictimBook, default_classes, fit_class,  # noqa: E402
                             detection_to_view, track_to_candidate)
from shravan_decision import declare  # noqa: E402

RED, GREEN, ORANGE_POD = (35, 35, 190), (50, 150, 45), (0, 120, 255)


def rubble(seed=0, w=640, h=480):
    """Grey/brown cluttered background with noise, like bricks and concrete."""
    rng = np.random.default_rng(seed)
    img = np.full((h, w, 3), 110, np.uint8)
    for _ in range(60):
        x, y = rng.integers(0, w), rng.integers(0, h)
        g = int(rng.integers(50, 200))
        tint = rng.integers(-12, 12, 3)  # slight brown/grey variation, low chroma
        col = tuple(int(np.clip(g + t, 0, 255)) for t in tint)
        cv2.rectangle(img, (x, y), (x + int(rng.integers(20, 120)), y + int(rng.integers(10, 60))), col, -1)
    noise = rng.normal(0, 6, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def shade(img, factor):
    return np.clip(img.astype(np.float32) * factor, 0, 255).astype(np.uint8)


def scene(seed=0, light=1.0, with_pod=False):
    img = rubble(seed)
    # red dummy, lit from one side (gradient 55%..100%)
    patch = np.zeros((120, 70, 3), np.float32) + RED
    patch *= np.linspace(0.55, 1.0, 70)[None, :, None]
    img[250:370, 120:190] = patch.astype(np.uint8)
    cv2.ellipse(img, (450, 330), (45, 30), 0, 0, 360, GREEN, -1)
    if with_pod:
        cv2.circle(img, (220, 350), 18, ORANGE_POD, -1)
    return shade(img, light)


class DetectorTests(unittest.TestCase):
    def setUp(self):
        self.det = ColourDetector(default_classes())

    def found(self, img):
        return sorted({d.colour for d in self.det.detect(img)})

    def test_finds_both_dummies(self):
        self.assertEqual(self.found(scene()), ["green", "red"])

    def test_dim_light(self):
        self.assertEqual(self.found(scene(light=0.6)), ["green", "red"])

    def test_bright_light(self):
        self.assertEqual(self.found(scene(light=1.25)), ["green", "red"])

    def test_no_false_alarms_on_bare_rubble(self):
        for seed in range(10):
            self.assertEqual(self.det.detect(rubble(seed)), [], f"seed {seed}")

    def test_one_box_per_dummy_despite_shading(self):
        for light in (1.0, 0.7, 0.5):
            reds = [d for d in self.det.detect(scene(light=light)) if d.colour == "red"]
            self.assertEqual(len(reds), 1, f"light {light}")
            x, y, w, h = reds[0].bbox
            self.assertLess(abs(x - 120), 8, f"light {light}: dark side of the dummy lost")
            self.assertLess(abs(w - 70), 12, f"light {light}")

    def test_ignores_brick_wood_and_skin(self):
        """Same hue family as red/orange/yellow dummies, but unsaturated."""
        img = rubble(3)
        for i, bgr in enumerate([(60, 80, 150), (50, 70, 130), (70, 110, 150), (120, 150, 200), (90, 120, 170)]):
            cv2.rectangle(img, (40 + 120 * i, 150), (130 + 120 * i, 260), bgr, -1)
        for light in (0.6, 1.0, 1.2):
            self.assertEqual(self.det.detect(shade(img, light)), [], f"light {light}")

    def test_background_tuning_rejects_dull_lookalikes(self):
        """A dull red dummy calibrated alone lets brick through; adding brick background fixes it."""
        rng = np.random.default_rng(0)   # dull red paint, shaded 50-110 %, with camera noise
        dummy = np.clip(np.array([40, 45, 160.]) * rng.uniform(.5, 1.1, (600, 1)) + rng.normal(0, 10, (600, 3)), 0, 255).astype(np.uint8)
        brick = np.array([[60, 80, 150], [50, 70, 130], [70, 95, 160], [55, 75, 140]] * 1500, np.uint8)
        plain = fit_class("red", dummy)
        tuned = fit_class("red", dummy, background_bgr=brick)
        lab = cv2.cvtColor(brick.reshape(-1, 1, 3), cv2.COLOR_BGR2LAB)
        dlab = cv2.cvtColor(dummy.reshape(-1, 1, 3), cv2.COLOR_BGR2LAB)
        self.assertGreater((plain.mask(lab) > 0).mean(), 0.5)
        self.assertLess((tuned.mask(lab) > 0).mean(), 0.05)
        self.assertGreaterEqual((tuned.mask(dlab) > 0).mean(), 0.9)

    def test_orange_pod_is_not_a_red_victim(self):
        dets = self.det.detect(scene(with_pod=True))
        self.assertEqual(sorted(d.colour for d in dets), ["green", "red"])

    def test_calibrated_class_and_pod_role(self):
        img = scene(with_pod=True)
        classes = [fit_class("red", img[260:360, 150:185].reshape(-1, 3)),
                   fit_class("orange", img[340:360, 212:228].reshape(-1, 3), role="pod")]
        dets = ColourDetector(classes).detect(img)
        self.assertEqual(sorted((d.colour, d.role) for d in dets), [("orange", "pod"), ("red", "victim")])

    def test_speed(self):
        img = scene()
        self.det.detect(img)
        t = time.perf_counter()
        for _ in range(50):
            self.det.detect(img)
        ms = (time.perf_counter() - t) / 50 * 1000
        print(f"\n  detect(): {ms:.2f} ms per 640x480 frame on this machine (4 colours)")
        self.assertLess(ms, 50)


class GeometryAndTrackingTests(unittest.TestCase):
    def test_bearing_sign_and_range(self):
        cam = CameraGeometry(height_m=0.28, tilt_deg=12.0)
        self.assertAlmostEqual(cam.bearing(320, 640), 0.0)
        self.assertGreater(cam.bearing(100, 640), 0)           # left of centre = positive
        self.assertAlmostEqual(cam.ground_range(240, 480), 0.28 / math.tan(math.radians(12)), places=3)
        self.assertIsNone(cam.ground_range(0, 480))             # above the horizon
        self.assertLess(cam.ground_range(470, 480), cam.ground_range(300, 480))

    def test_flicker_is_not_persistent(self):
        det, tr = ColourDetector(default_classes()), Tracker(window=10)
        good, empty = scene(), rubble(0)
        for i in range(10):
            tracks = tr.update(det.detect(good if i % 4 == 0 else empty), 640)
        self.assertTrue(all(t.persistence < 0.6 for t in tracks))

    def test_steady_target_declares_with_two_views(self):
        det, tr = ColourDetector(default_classes()), Tracker(window=10)
        for _ in range(10):
            tracks = tr.update(det.detect(scene()), 640)
        red = next(t for t in tracks if t.colour == "red")
        self.assertGreaterEqual(red.persistence, 0.9)
        # same dummy seen from two robot positions 0.3 m apart: compute views that agree
        target = (1.5, 0.4)
        views = []
        for pos in [(0.0, 0.0), (0.3, 0.0)]:
            d = red.last
            d.bearing_rad = math.atan2(target[1] - pos[1], target[0] - pos[0])
            d.range_m = math.dist(pos, target)
            views.append(detection_to_view(d, pos, 0.0))
        cand = track_to_candidate(red, views)
        self.assertTrue(declare(cand, t_s=30.0))       # colour 1.0 + parallax 0.8 = 1.8
        self.assertFalse(declare(track_to_candidate(red, views[:1]), t_s=30.0))

    def test_victim_book_parallax_and_served_skip(self):
        det, tr, book = ColourDetector(default_classes()), Tracker(window=10), VictimBook()
        target = (1.5, 0.4)
        for i in range(10):
            pos = (0.04 * i, 0.0)                      # robot creeps 0.36 m forward
            tracks = tr.update(det.detect(scene()), 640)
            for t in tracks:                           # stand-in for real geometry: aim every view at the target
                t.last.bearing_rad = math.atan2(target[1] - pos[1], target[0] - pos[0])
                t.last.range_m = math.dist(pos, target)
            book.update([t for t in tracks if t.colour == "red"], pos, 0.0)
        cands = book.candidates(tracks)
        self.assertEqual(len(cands), 1)
        self.assertTrue(declare(cands[0], t_s=30.0))
        book.note_pod_dropped((1.4, 0.3))               # pod delivered beside it
        self.assertEqual(book.candidates(tracks), [])


if __name__ == "__main__":
    unittest.main()
