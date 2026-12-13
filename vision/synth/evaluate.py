"""Score the colour detector on the synthetic dataset.

    vision/.venv/bin/python vision/synth/evaluate.py

1. Calibration, done the way it would be at the venue: for each colour, pixels from a few
   dummies in the separate calib/ set (inside their masks, edges trimmed) -> fit_class.
2. Run the detector on every test image; match each detection to the labelled object that
   fills most of its box (from the instance masks).
3. Report recall by distance, visibility, colour, dummy type and light; false alarms per image
   by source (rubble/floor, pod, decoy); colour mix-ups; range error; speed.
The same calibration pixels also fit a conventional HSV inRange detector for comparison.
Writes vision/synth/RESULTS.md and failure galleries in vision/synth/data/report/.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from colour_detector import ColourDetector, WORK_WIDTH, fit_class  # noqa: E402

DATA = HERE / "data"
MIN_PX = 60            # a dummy must show at least this many pixels (at 640x480) to count
SAMPLES_PER_COLOUR = 6


def load(split):
    return [json.loads(l) for l in open(DATA / split / "meta.jsonl")]


def calibration_pixels(meta):
    """Up to SAMPLES_PER_COLOUR clearly visible dummies per colour, as a person would pick."""
    px = defaultdict(list)
    count = defaultdict(int)
    background = []
    for m in meta:
        img = cv2.imread(str(DATA / "calib" / "images" / f"{m['image']}.jpg"))
        inst = cv2.imread(str(DATA / "calib" / "masks" / f"{m['image']}.png"), cv2.IMREAD_GRAYSCALE)
        dummy_ids = [o["id"] for o in m["objects"] if o["kind"] == "dummy"]
        background.append(img[~np.isin(inst, dummy_ids)][::7])   # everything that is not a dummy
        for o in m["objects"]:
            if o["kind"] != "dummy" or o["px"] < 400 or o["visible_frac"] < 0.6 or count[o["colour"]] >= SAMPLES_PER_COLOUR:
                continue
            mask = cv2.erode((inst == o["id"]).astype(np.uint8), np.ones((5, 5), np.uint8))
            if o["type"] == "tag_vest":   # only the vest is coloured; a person would box the vest
                continue
            if mask.sum() < 100:
                continue
            px[o["colour"]].append(img[mask.astype(bool)])
            count[o["colour"]] += 1
    return {c: np.concatenate(v) for c, v in px.items()}, dict(count), np.concatenate(background)


class HSVDetector(ColourDetector):
    """Conventional baseline: calibrated cv2.inRange on H, S, V (2nd-98th percentile bounds)."""

    def __init__(self, pixels: dict, **kw):
        super().__init__(classes=[], **kw)
        self.bounds = {}
        for name, bgr in pixels.items():
            hsv = cv2.cvtColor(bgr.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(int)
            h = hsv[:, 0]
            wrap = np.percentile(h, 98) - np.percentile(h, 2) > 90      # red straddles 0/180
            if wrap:
                h = (h + 90) % 180
            lo, hi = np.percentile(h, [2, 98])
            s_lo, v_lo = np.percentile(hsv[:, 1], 2), np.percentile(hsv[:, 2], 2)
            self.bounds[name] = (lo, hi, wrap, s_lo, v_lo)
        self.names = list(pixels)

    def masks(self, frame_bgr):
        h, w = frame_bgr.shape[:2]
        scale = WORK_WIDTH / w if w > WORK_WIDTH else 1.0
        small = cv2.resize(frame_bgr, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (5, 5), 0)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV).astype(int)
        out = {}
        for name, (lo, hi, wrap, s_lo, v_lo) in self.bounds.items():
            hh = (hsv[..., 0] + 90) % 180 if wrap else hsv[..., 0]
            m = ((hh >= lo) & (hh <= hi) & (hsv[..., 1] >= s_lo) & (hsv[..., 2] >= v_lo)).astype(np.uint8) * 255
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, self._kernel)
            out[name] = cv2.morphologyEx(m, cv2.MORPH_CLOSE, self._kernel, iterations=2)
        return out, scale

    def detect(self, frame_bgr):
        from colour_detector import ColourClass
        self.classes = [ColourClass(n, 0.0) for n in self.names]    # names/roles for the base class loop
        return super().detect(frame_bgr)


def bin_of(v, edges, labels):
    for e, l in zip(edges, labels):
        if v < e:
            return l
    return labels[-1]


DIST = ([1.0, 2.0, 3.0, 99], ["0.45-1 m", "1-2 m", "2-3 m", "3-3.5 m"])
VIS = ([0.25, 0.5, 0.75, 99], ["<25% visible", "25-50%", "50-75%", "75-100%"])
LIGHT = ([0.25, 0.35, 99], ["dim (ambient<0.25)", "medium", "bright"])


def evaluate(det, meta, gallery_dir=None):
    stats = defaultdict(lambda: [0, 0])           # key -> [found, total]
    fp = defaultdict(int)
    confusion = defaultdict(int)
    range_err, times = [], []
    fn_cases, fp_cases = [], []
    n_images = len(meta)
    tp = dups = 0
    for m in meta:
        img = cv2.imread(str(DATA / "test" / "images" / f"{m['image']}.jpg"))
        inst = cv2.imread(str(DATA / "test" / "masks" / f"{m['image']}.png"), cv2.IMREAD_GRAYSCALE)
        t = time.perf_counter()
        dets = det.detect(img)
        times.append(time.perf_counter() - t)
        objs = {o["id"]: o for o in m["objects"]}
        hit = set()
        for d in dets:
            x, y, w, h = d.bbox
            ids, counts = np.unique(inst[y:y + h, x:x + w], return_counts=True)
            keep = ids != 0
            ids, counts = ids[keep], counts[keep]
            if len(ids) and counts.max() >= 0.2 * w * h * d.fill:
                o = objs[int(ids[counts.argmax()])]
                if o["kind"] == "dummy":
                    if o["id"] in hit:
                        dups += 1
                        continue
                    hit.add(o["id"])
                    if o["px"] >= MIN_PX:
                        tp += 1
                        confusion[(o["colour"], d.colour)] += 1
                        if d.range_m is not None:
                            range_err.append((d.range_m - o["dist"]) / o["dist"])
                    continue
                fp[o["kind"] + (" (orange pod)" if o["kind"] == "pod" else f" ({o['type']})")] += 1
                fp_cases.append((m["image"], d.bbox, f"{d.colour} on {o['kind']}"))
            else:
                fp["rubble / floor / wall"] += 1
                fp_cases.append((m["image"], d.bbox, f"{d.colour} on rubble"))
        for o in m["objects"]:
            if o["kind"] != "dummy" or o["px"] < MIN_PX:
                continue
            found = o["id"] in hit
            for key in ("all", "dist " + bin_of(o["dist"], *DIST), "vis " + bin_of(o["visible_frac"], *VIS),
                        "colour " + o["colour"], "type " + o["type"], "light " + bin_of(m["ambient"], *LIGHT)):
                stats[key][0] += found
                stats[key][1] += 1
            if not found:
                fn_cases.append((m["image"], o["bbox"], f"{o['colour']} {o['type']} {o['dist']:.1f}m vis {o['visible_frac']:.0%}"))
    n_fp = sum(fp.values())
    out = {"stats": stats, "fp": fp, "n_fp": n_fp, "tp": tp, "dups": dups, "n_images": n_images,
           "precision": tp / (tp + n_fp) if tp + n_fp else 0.0, "confusion": confusion,
           "range_err": np.array(range_err), "ms": 1000 * float(np.mean(times))}
    if gallery_dir:
        gallery(fn_cases, gallery_dir / "missed.jpg")
        gallery(fp_cases, gallery_dir / "false_alarms.jpg")
    return out


def gallery(cases, path, n=24):
    rng = np.random.default_rng(0)
    pick = [cases[i] for i in rng.permutation(len(cases))[:n]]
    tiles = []
    for name, (x, y, w, h), text in pick:
        img = cv2.imread(str(DATA / "test" / "images" / f"{name}.jpg"))
        cx, cy = x + w // 2, y + h // 2
        half = max(60, int(max(w, h) * 0.9))
        x0, y0 = max(0, cx - half), max(0, cy - half)
        crop = img[y0:cy + half, x0:cx + half].copy()
        cv2.rectangle(crop, (x - x0, y - y0), (x - x0 + w, y - y0 + h), (255, 255, 255), 1)
        crop = cv2.resize(crop, (200, 200))
        cv2.rectangle(crop, (0, 180), (200, 200), (0, 0, 0), -1)
        cv2.putText(crop, text[:30], (3, 195), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1)
        tiles.append(crop)
    while len(tiles) % 6:
        tiles.append(np.zeros((200, 200, 3), np.uint8))
    if tiles:
        path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(path), np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]))


def pct(a, b):
    return f"{100 * a / b:.0f}% ({a}/{b})" if b else "-"


def main():
    pixels, counts, background = calibration_pixels(load("calib"))
    plain = [fit_class(c, px) for c, px in sorted(pixels.items())]
    tuned = [fit_class(c, px, background_bgr=background) for c, px in sorted(pixels.items())]
    test = load("test")
    runs = {"Ours, background-tuned": evaluate(ColourDetector(tuned), test, DATA / "report"),
            "Ours, dummy pixels only": evaluate(ColourDetector(plain), test),
            "HSV inRange": evaluate(HSVDetector(pixels), test)}
    names = list(runs)
    R = list(runs.values())

    def row(label, fn):
        return f"| {label} | " + " | ".join(fn(r) for r in R) + " |"

    n_none = sum(1 for m in test if not any(o["kind"] == "dummy" and o["px"] >= MIN_PX for o in m["objects"]))
    L = ["# Colour detector on the synthetic dataset", "",
         f"{len(test)} test images, {R[0]['stats']['all'][1]} visible dummies (>= {MIN_PX} px), {n_none} images with none. "
         f"Calibrated on {sum(counts.values())} dummies from a separate set ({', '.join(f'{k} {v}' for k, v in sorted(counts.items()))}); "
         "the background-tuned version also saw the non-dummy pixels of those calibration images (one empty-arena frame at the venue does the same).", "",
         "These are rendered scenes, not photographs. Read the numbers as a comparison between conditions and methods, "
         "not as the accuracy to expect in the arena. Dummy colours were drawn from a wide range on purpose "
         "(saturation 0.55-1, brightness 0.45-1), so some dummies are as dull as brick.", "",
         "## Summary", "", "| | " + " | ".join(names) + " |", "|---|" + "---|" * len(R),
         row("Dummies found (recall)", lambda r: pct(*r["stats"]["all"])),
         row("Detections that are dummies (precision)", lambda r: f"{100 * r['precision']:.0f}%"),
         row("False alarms per image", lambda r: f"{r['n_fp'] / r['n_images']:.2f}"),
         row("Duplicate boxes on one dummy", lambda r: str(r["dups"])),
         row("Detection time per frame (this Mac)", lambda r: f"{r['ms']:.1f} ms"),
         "", "## Recall by condition", "", "| Condition | " + " | ".join(names) + " |", "|---|" + "---|" * len(R)]
    for prefix in ("dist", "vis", "light", "colour", "type"):
        for key in sorted(k for k in R[0]["stats"] if k.startswith(prefix)):
            L.append(row(key, lambda r, key=key: pct(*r["stats"][key])))
    L += ["", "## False alarms by source", "", "| Source | " + " | ".join(names) + " |", "|---|" + "---|" * len(R)]
    for k in sorted(set().union(*(r["fp"] for r in R))):
        L.append(row(k, lambda r, k=k: str(r["fp"].get(k, 0))))
    wrong = {k: v for k, v in R[0]["confusion"].items() if k[0] != k[1]}
    L += ["", f"## Colour mix-ups ({names[0]})", "",
          (", ".join(f"{a} reported as {b}: {v}" for (a, b), v in sorted(wrong.items(), key=lambda kv: -kv[1])) or "none") + ".", ""]
    e = R[0]["range_err"]
    if len(e):
        L += [f"## Range estimate ({names[0]})", "",
              f"Median error {100 * np.median(e):+.0f}%, middle 80% between {100 * np.percentile(e, 10):+.0f}% and {100 * np.percentile(e, 90):+.0f}%. "
              "Camera height and tilt vary per image (0.26-0.30 m, 9-15 deg) while the detector assumes 0.28 m and 12 deg, "
              "so this includes the error from not measuring the mast. Dummies standing on rubble also read too far.", ""]
    L += ["## Calibrated gates (background-tuned)", "", "| Colour | Hue | Window | Min saturation |", "|---|---|---|---|"]
    L += [f"| {c.name} | {c.hue_deg:.0f} | ±{c.max_sigma * c.hue_sigma_deg:.0f} | {c.min_sat:.2f} |" for c in tuned]
    L += ["", "Galleries of random misses and false alarms (background-tuned): `data/report/missed.jpg`, `data/report/false_alarms.jpg`."]
    (HERE / "RESULTS.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
