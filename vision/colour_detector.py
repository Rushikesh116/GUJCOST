"""Lightweight colour-coded dummy detector for SHRAVAN (no thermal camera needed).

The "model" is, per colour, a Gaussian on the hue angle in the CIELAB a*/b* plane plus a
minimum saturation (chroma / L*). Both stay nearly constant when the light dims or a shadow
falls, unlike raw RGB or a/b values; the saturation gate rejects brick, wood, skin and concrete
that share a dummy's hue but not its paint. Each colour is calibrated in
under a minute from a box drawn around the real dummy under the real lighting
(see calibrate.py), and the whole pipeline is a few NumPy/OpenCV operations per frame.

Pipeline per frame:
    resize -> blur -> Lab -> per-colour Mahalanobis mask -> open/close
    -> connected components -> size/shape filters -> Detection list
Tracker turns per-frame detections into tracks with a persistence score, and
`track_to_candidate` hands them to code/shravan_decision.py.

Coordinates follow the robot convention: x forward, y left, bearings positive to the left.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, asdict
from pathlib import Path

import cv2
import numpy as np

WORK_WIDTH = 320  # frames are processed at this width; 320x240 is plenty for ~0.3 m dummies at 2 m


# --------------------------------------------------------------------------- colour model
def lab_features(lab: np.ndarray):
    """Per-pixel (L, chroma, hue_deg, saturation) from an OpenCV 8-bit Lab image.
    Hue and saturation (chroma / L) barely move when the light dims or a shadow falls;
    raw a/b values shrink towards grey, which is why they are not used directly."""
    L = lab[..., 0].astype(np.float32)
    a = lab[..., 1].astype(np.float32) - 128
    b = lab[..., 2].astype(np.float32) - 128
    chroma = np.hypot(a, b)
    hue = np.degrees(np.arctan2(b, a))
    sat = chroma / np.maximum(L, 30.0)
    return L, chroma, hue, sat


@dataclass
class ColourClass:
    name: str
    hue_deg: float               # mean hue angle in the Lab a/b plane (red ~30, yellow ~95, green ~140, blue ~-75)
    hue_sigma_deg: float = 7.0   # spread of the dummy's hue
    max_sigma: float = 2.5       # accept |hue - mean| <= max_sigma * hue_sigma
    min_sat: float = 0.45        # chroma / L: paint is saturated, brick/wood/skin/concrete are not
    min_chroma: float = 12.0     # noise floor: hue is meaningless on near-grey pixels
    l_range: tuple = (15, 250)   # usable brightness window (rejects black and blown-out pixels)
    role: str = "victim"         # "victim" or "pod" (pods are detected so served victims can be skipped)

    def mask(self, lab: np.ndarray, feats=None) -> np.ndarray:
        L, chroma, hue, sat = feats if feats is not None else lab_features(lab)
        dh = np.abs((hue - self.hue_deg + 180.0) % 360.0 - 180.0)
        ok = ((dh <= self.max_sigma * self.hue_sigma_deg) & (sat >= self.min_sat) & (chroma >= self.min_chroma)
              & (L >= self.l_range[0]) & (L <= self.l_range[1]))
        return ok.astype(np.uint8) * 255


def default_classes() -> list[ColourClass]:
    """Uncalibrated starting point around typical paint colours.
    Always recalibrate on the real dummies under the arena lights before a run."""
    refs = {"red": (40, 40, 200), "green": (60, 160, 50), "blue": (190, 90, 20), "yellow": (30, 210, 230)}
    out = []
    for name, bgr in refs.items():
        lab = cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2LAB)
        out.append(ColourClass(name, float(lab_features(lab)[2][0, 0])))
    return out


def fit_class(name: str, bgr_pixels: np.ndarray, role: str = "victim", max_sigma: float = 3.0,
              background_bgr: np.ndarray | None = None, keep: float = 0.9) -> ColourClass:
    """Fit one colour from sample pixels (N x 3 BGR uint8), e.g. a box drawn on the dummy.
    With background_bgr (pixels of the arena without dummies) the gates are tuned so the
    rubble lets through as little as possible; strongly recommended."""
    px = np.asarray(bgr_pixels, np.uint8).reshape(-1, 1, 3)
    L, chroma, hue, sat = (f.ravel().astype(np.float64) for f in lab_features(cv2.cvtColor(px, cv2.COLOR_BGR2LAB)))
    coloured = chroma >= 12
    if coloured.sum() < 20:
        raise ValueError(f"{name}: the selected area is almost grey; draw the box inside the coloured paint")
    L, hue, sat = L[coloured], hue[coloured], sat[coloured]
    r = np.radians(hue)
    mean = math.degrees(math.atan2(np.sin(r).mean(), np.cos(r).mean()))   # circular mean
    dev = (hue - mean + 180) % 360 - 180
    lo, hi = np.percentile(L, [2, 98])
    sigma = float(max(4.0, dev.std()))
    cls = ColourClass(name, mean, hue_sigma_deg=sigma, max_sigma=max_sigma,
                      min_sat=float(max(0.25, 0.6 * np.percentile(sat, 10))),
                      l_range=(float(max(10, lo - 50)), float(min(252, hi + 30))), role=role)
    if background_bgr is not None:
        tune_against_background(cls, hue, sat, background_bgr, keep=keep)
    return cls


def tune_against_background(cls: ColourClass, hue, sat, background_bgr, keep: float = 0.9):
    """Pick the hue window and saturation cut-off that keep at least `keep` of the dummy's
    pixels while letting through as few background pixels as possible.
    background_bgr: pixels from the arena without dummies (rubble, floor, walls, pods)."""
    bg = np.asarray(background_bgr, np.uint8).reshape(-1, 1, 3)
    if len(bg) > 200_000:
        bg = bg[np.random.default_rng(0).choice(len(bg), 200_000, replace=False)]
    _, bchroma, bhue, bsat = (f.ravel() for f in lab_features(cv2.cvtColor(bg, cv2.COLOR_BGR2LAB)))
    bdev = np.abs((bhue - cls.hue_deg + 180) % 360 - 180)
    pdev = np.abs((hue - cls.hue_deg + 180) % 360 - 180)
    bvalid = bchroma >= cls.min_chroma
    best = None
    for half in np.arange(8.0, 36.0, 2.0):
        for ms in np.arange(0.20, 1.21, 0.025):
            kept = np.mean((pdev <= half) & (sat >= ms))
            if kept < keep:
                continue
            leak = np.mean(bvalid & (bdev <= half) & (bsat >= ms))
            score = (leak, -kept)
            if best is None or score < best[0]:
                best = (score, half, ms)
    if best is None:   # cannot reach `keep` at all: fall back to the widest window
        return cls
    _, half, ms = best
    cls.max_sigma = float(half / cls.hue_sigma_deg)
    cls.min_sat = float(ms)
    return cls


def save_classes(classes, path):
    Path(path).write_text(json.dumps([asdict(c) for c in classes], indent=2))


def load_classes(path=None) -> list[ColourClass]:
    if path and Path(path).exists():
        return [ColourClass(**{**d, "l_range": tuple(d["l_range"])}) for d in json.loads(Path(path).read_text())]
    return default_classes()


# --------------------------------------------------------------------------- camera geometry
@dataclass
class CameraGeometry:
    """Pinhole camera on the mast. Defaults: OV5647 (53.5 x 41.4 deg FOV), lens 0.28 m above
    the ground, pitched 12 deg down (spec section 4). Replace with measured values."""
    hfov_deg: float = 53.5
    vfov_deg: float = 41.4
    height_m: float = 0.28
    tilt_deg: float = 12.0

    def bearing(self, u: float, width: int) -> float:
        fx = (width / 2) / math.tan(math.radians(self.hfov_deg / 2))
        return -math.atan((u - width / 2) / fx)          # left of centre = positive

    def ground_range(self, v: float, height: int) -> float | None:
        """Distance along the ground to the pixel row v, assuming it touches the floor."""
        fy = (height / 2) / math.tan(math.radians(self.vfov_deg / 2))
        below = math.radians(self.tilt_deg) + math.atan((v - height / 2) / fy)
        if below <= math.radians(1.0):
            return None                                      # at/above horizon: no ground hit
        return self.height_m / math.tan(below)


# --------------------------------------------------------------------------- detection
@dataclass
class Detection:
    colour: str
    role: str
    bbox: tuple            # x, y, w, h in original-frame pixels
    area_frac: float       # blob area / frame area
    fill: float            # blob area / bbox area (solidity proxy)
    centroid: tuple        # original-frame pixels
    bearing_rad: float
    range_m: float | None  # from the bottom edge of the blob meeting the floor


@dataclass
class DetectorConfig:
    min_area_frac: float = 0.0008   # ~60 px at 320x240 (chosen on the synthetic set, see synth/RESULTS.md)
    max_area_frac: float = 0.60
    min_fill: float = 0.30          # rejects thin streaks/edges
    max_aspect: float = 6.0
    blur: int = 5
    morph: int = 3


class ColourDetector:
    def __init__(self, classes=None, camera: CameraGeometry | None = None, config: DetectorConfig | None = None):
        self.classes = classes or default_classes()
        self.camera = camera or CameraGeometry()
        self.cfg = config or DetectorConfig()
        k = self.cfg.morph
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))

    def masks(self, frame_bgr: np.ndarray):
        h, w = frame_bgr.shape[:2]
        scale = WORK_WIDTH / w if w > WORK_WIDTH else 1.0
        small = cv2.resize(frame_bgr, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA) if scale < 1 else frame_bgr
        if self.cfg.blur > 1:
            small = cv2.GaussianBlur(small, (self.cfg.blur, self.cfg.blur), 0)
        lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
        feats = lab_features(lab)
        out = {}
        for c in self.classes:
            m = c.mask(lab, feats)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, self._kernel)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, self._kernel, iterations=2)
            out[c.name] = m
        return out, scale

    def detect(self, frame_bgr: np.ndarray) -> list[Detection]:
        H, W = frame_bgr.shape[:2]
        masks, scale = self.masks(frame_bgr)
        dets = []
        for c in self.classes:
            m = masks[c.name]
            total = m.shape[0] * m.shape[1]
            n, _, stats, cents = cv2.connectedComponentsWithStats(m, connectivity=8)
            for x, y, w, h, area, cx_s, cy_s in self._merge_parts(stats[1:n], cents[1:n]):
                frac = area / total
                if not (self.cfg.min_area_frac <= frac <= self.cfg.max_area_frac):
                    continue
                fill = area / float(w * h)
                if fill < self.cfg.min_fill or max(w / h, h / w) > self.cfg.max_aspect:
                    continue
                s = 1.0 / scale
                bx, by, bw, bh = (round(x * s), round(y * s), round(w * s), round(h * s))
                cx, cy = cx_s * s, cy_s * s
                dets.append(Detection(c.name, c.role, (bx, by, bw, bh), float(frac), float(fill), (float(cx), float(cy)),
                                      self.camera.bearing(cx, W), self.camera.ground_range(by + bh, H)))
        dets.sort(key=lambda d: d.area_frac, reverse=True)
        return dets

    def _merge_parts(self, stats, cents):
        """Join same-colour pieces that nearly touch (a mannequin's arms, legs and torso, or a
        dummy split by a shadow line) into one object. Yields x, y, w, h, area, cx, cy."""
        parts = [(int(x), int(y), int(w), int(h), int(a), float(c[0]), float(c[1]))
                 for (x, y, w, h, a), c in zip(stats, cents) if a >= 4]
        parent = list(range(len(parts)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for i, (xi, yi, wi, hi, *_) in enumerate(parts):
            gi = max(3, 0.3 * min(wi, hi))
            for j in range(i + 1, len(parts)):
                xj, yj, wj, hj = parts[j][:4]
                gap = max(gi, 0.3 * min(wj, hj))
                if xi - gap <= xj + wj and xj - gap <= xi + wi and yi - gap <= yj + hj and yj - gap <= yi + hi:
                    parent[find(i)] = find(j)
        groups = {}
        for i, p in enumerate(parts):
            groups.setdefault(find(i), []).append(p)
        for g in groups.values():
            x0 = min(p[0] for p in g)
            y0 = min(p[1] for p in g)
            x1 = max(p[0] + p[2] for p in g)
            y1 = max(p[1] + p[3] for p in g)
            area = sum(p[4] for p in g)
            cx = sum(p[5] * p[4] for p in g) / area
            cy = sum(p[6] * p[4] for p in g) / area
            yield x0, y0, x1 - x0, y1 - y0, area, cx, cy


# --------------------------------------------------------------------------- tracking
@dataclass
class Track:
    tid: int
    colour: str
    role: str
    last: Detection
    hits: list = field(default_factory=list)   # 1/0 per frame since the track started (bounded window)
    missed: int = 0

    @property
    def persistence(self) -> float:
        return sum(self.hits) / len(self.hits) if self.hits else 0.0


class Tracker:
    """Associates detections frame to frame by colour and image position, so a single
    flicker cannot declare a victim. persistence feeds MIN_PERSISTENCE in shravan_decision."""

    def __init__(self, window: int = 10, max_jump_frac: float = 0.15, drop_after: int = 15):
        self.window, self.max_jump, self.drop_after = window, max_jump_frac, drop_after
        self.tracks: list[Track] = []
        self._next = 1

    def update(self, dets: list[Detection], frame_w: int) -> list[Track]:
        unmatched = list(dets)
        for t in self.tracks:
            best, best_d = None, self.max_jump * frame_w
            for d in unmatched:
                if d.colour != t.colour:
                    continue
                dist = math.dist(d.centroid, t.last.centroid)
                if dist < best_d:
                    best, best_d = d, dist
            if best is not None:
                unmatched.remove(best)
                t.last, t.missed = best, 0
                t.hits.append(1)
            else:
                t.missed += 1
                t.hits.append(0)
            del t.hits[:-self.window]
        for d in unmatched:
            self.tracks.append(Track(self._next, d.colour, d.role, d, [1]))
            self._next += 1
        self.tracks = [t for t in self.tracks if t.missed < self.drop_after]
        return self.tracks


# --------------------------------------------------------------------------- hand-off to the decision logic
def detection_to_view(det: Detection, robot_xy, robot_yaw_rad: float):
    """Turn a detection into a world-frame View (needs the robot pose from IMU/odometry)."""
    from shravan_decision import View  # code/ must be on sys.path
    if det.range_m is None:
        return None
    return View(tuple(robot_xy), robot_yaw_rad + det.bearing_rad, det.range_m)


def track_to_candidate(track: Track, views=()):
    from shravan_decision import Candidate
    return Candidate(track.tid, {"colour"}, track.persistence, [v for v in views if v is not None])


class VictimBook:
    """Collects world-frame views of each tracked dummy as the robot moves, so the same dummy
    seen from two places >= MIN_BASELINE_M apart earns the parallax bonus, and skips dummies
    with a pod already on the floor next to them (spec: do not re-serve a victim).
    Needs the robot pose each frame (IMU heading + odometry/ToF estimate)."""

    def __init__(self, min_step_m: float = 0.20, served_radius_m: float = 0.7):
        self.min_step, self.served_r = min_step_m, served_radius_m
        self.views: dict[int, list] = {}
        self.pods_xy: list[tuple] = []

    def update(self, tracks, robot_xy, robot_yaw_rad):
        for t in tracks:
            if t.missed:
                continue
            v = detection_to_view(t.last, robot_xy, robot_yaw_rad)
            if v is None:
                continue
            if t.role == "pod":
                self.pods_xy.append(v.target_xy())
                continue
            vs = self.views.setdefault(t.tid, [])
            # A new view only once the robot has moved min_step from where the last one was taken.
            # (Replacing the last view instead would drag that anchor along in small steps, and
            # a slowly creeping robot would never collect two views far enough apart.)
            if not vs or math.dist(vs[-1].robot_xy, v.robot_xy) >= self.min_step:
                vs.append(v)

    def note_pod_dropped(self, xy):
        self.pods_xy.append(tuple(xy))

    def candidates(self, tracks):
        out = []
        for t in tracks:
            if t.role != "victim" or t.tid not in self.views:
                continue
            where = self.views[t.tid][-1].target_xy()
            if any(math.dist(where, p) <= self.served_r for p in self.pods_xy):
                continue
            out.append(track_to_candidate(t, self.views[t.tid]))
        return out


def draw(frame, dets, tracks=None):
    """Overlay for the live demo / judges' video."""
    colours = {"red": (0, 0, 255), "green": (0, 200, 0), "blue": (255, 120, 0), "yellow": (0, 220, 255)}
    pers = {id(t.last): t.persistence for t in (tracks or [])}
    for d in dets:
        x, y, w, h = d.bbox
        col = colours.get(d.colour, (255, 255, 255))
        cv2.rectangle(frame, (x, y), (x + w, y + h), col, 2)
        rng = f"{d.range_m:.2f} m" if d.range_m is not None else "?"
        label = f"{d.colour} {math.degrees(d.bearing_rad):+.0f} deg {rng}"
        if id(d) in pers:
            label += f" p={pers[id(d)]:.1f}"
        cv2.putText(frame, label, (x, max(14, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 2)
    return frame
