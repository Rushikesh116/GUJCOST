"""Victim declaration and pod allocation for SHRAVAN (fix for design_review.md fault 1).

Old rule (proposal 12.5): a single-cue arena needs 'primary sign + one corroborating sign' where the only corroborating
signs are motion and sound. Static dummies give neither, so nothing is ever declared and no pod is ever dropped.

New rule: independent evidence = modalities (heat, colour) + a second independent VIEW (parallax) + optional motion/sound.
A static dummy in a single-cue arena reaches the threshold with its own cue plus parallax. The threshold relaxes late in the
run so an unspent pod is never worth more than a delivered one.
"""
import math
from dataclasses import dataclass, field

WEIGHTS = {"heat": 1.0, "colour": 1.0, "parallax": 0.8, "motion": 0.5, "sound": 0.5}
T_RELAX, T_FORCE = 120.0, 200.0      # seconds: threshold starts to fall, then reaches the single-sign level
THRESH_NORMAL, THRESH_FORCED = 1.8, 1.0
MIN_PERSISTENCE = 0.6                # fraction of recent frames in which the cue was present (rejects flicker)
MIN_BASELINE_M, AGREE_M = 0.20, 0.25  # parallax: views at least 20 cm apart, estimated positions within 25 cm


def threshold(t_s: float) -> float:
    if t_s <= T_RELAX:
        return THRESH_NORMAL
    if t_s >= T_FORCE:
        return THRESH_FORCED
    f = (t_s - T_RELAX) / (T_FORCE - T_RELAX)
    return THRESH_NORMAL + f * (THRESH_FORCED - THRESH_NORMAL)


@dataclass
class View:
    robot_xy: tuple      # metres, world frame
    bearing_rad: float   # world-frame bearing to the blob centroid
    range_m: float       # ToF or thermal-size range estimate

    def target_xy(self):
        return (self.robot_xy[0] + self.range_m * math.cos(self.bearing_rad),
                self.robot_xy[1] + self.range_m * math.sin(self.bearing_rad))


def parallax_ok(views) -> bool:
    """True if two views from different places agree on where the object is."""
    for i in range(len(views)):
        for j in range(i + 1, len(views)):
            a, b = views[i], views[j]
            if math.dist(a.robot_xy, b.robot_xy) >= MIN_BASELINE_M and math.dist(a.target_xy(), b.target_xy()) <= AGREE_M:
                return True
    return False


@dataclass
class Candidate:
    cid: int
    signs: set = field(default_factory=set)       # subset of {"heat","colour","motion","sound"}
    persistence: float = 0.0
    views: list = field(default_factory=list)

    def score(self) -> float:
        s = sum(WEIGHTS[x] for x in self.signs)
        if parallax_ok(self.views):
            s += WEIGHTS["parallax"]
        return s


def declare(c: Candidate, t_s: float) -> bool:
    return c.persistence >= MIN_PERSISTENCE and c.score() >= threshold(t_s)


def declare_old(c: Candidate, preset: str) -> bool:
    """The proposal's rule, kept only so tests can show it failing."""
    corrob = bool(c.signs & {"motion", "sound"})
    if preset == "both":
        return {"heat", "colour"} <= c.signs
    if preset == "colour_only":
        return "colour" in c.signs and corrob
    if preset == "thermal_only":
        return "heat" in c.signs and corrob
    raise ValueError(preset)


def allocate_pods(cands, t_s: float, pods_left: int):
    """Declared candidates, best score first, at most one pod each."""
    ok = [c for c in cands if declare(c, t_s)]
    ok.sort(key=lambda c: c.score(), reverse=True)
    return [c.cid for c in ok[:pods_left]]
