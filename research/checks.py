# Design checks for SHRAVAN v1 (proposal) vs v2. Run: python3 -I checks.py
import math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
out = []
def say(s): print(s); out.append(s)

# 1) Pod self-righting. v1: cylinder r=30, R45 base cap, CG 32 mm.
r, Rc, zcg = 30.0, 45.0, 32.0
alpha = math.degrees(math.asin(r / Rc)); cap = Rc - math.sqrt(Rc**2 - r**2)
tip = math.degrees(math.atan(r / (zcg - cap))); barrier = math.hypot(r, zcg - cap)
say(f"- v1 pod: cap rim at {alpha:.1f} deg tilt, cap depth {cap:.1f} mm; tips over past {tip:.1f} deg; "
    f"CG height upright {zcg:.0f} mm, at barrier {barrier:.1f} mm, lying on side {r:.0f} mm -> side is the LOWER-energy rest: "
    f"bistable, does NOT self-right from a side landing.")

def water_cg(vol_ml, a_in, wall=2.0):
    """CG height (from outer bottom) of water in a hemispherical-bottom capsule of inner radius a_in."""
    v = vol_ml * 1000.0; vh = 2/3 * math.pi * a_in**3
    if v <= vh:  # partial spherical cap: solve for h
        lo, hi = 0.0, a_in
        for _ in range(60):
            h = (lo + hi) / 2
            if math.pi * h * h * (3 * a_in - h) / 3 < v: lo = h
            else: hi = h
        d = 3 * (2 * a_in - h)**2 / (4 * (3 * a_in - h))  # centroid distance from sphere centre
        return wall + a_in - d
    zh = wall + a_in - 3 * a_in / 8; hc = (v - vh) / (math.pi * a_in**2)
    zc = wall + a_in + hc / 2
    return (vh * zh + (v - vh) * zc) / v

def pod(name, R, parts):
    m = sum(p[0] for p in parts); z = sum(p[0] * p[1] for p in parts) / m
    say(f"- {name}: base hemisphere R{R:.0f}, mass {m:.0f} g, CG {z:.1f} mm, CG/R = {z/R:.2f}, "
        f"righting margin R-CG = {R-z:.1f} mm -> {'self-rights (target CG/R <= 0.65)' if z/R <= 0.65 else 'marginal: lower the CG'}")

R = 35.0; wz = water_cg(100, R - 2)
pod("v2 pod Config B (70 mm capsule, 100 ml, 90 g steel shot, 20 g puck)", R, [(100, wz), (90, 4), (40, 40), (20, 45)])
pod("v2 pod Config A (70 mm capsule, 100 ml, 100 g steel shot)", R, [(100, wz), (100, 4), (40, 40)])
pod("v2 pod with only 30 g ballast (shows why ballast is needed)", R, [(100, wz), (30, 4), (40, 40), (20, 45)])

# 2) Mission time budget (4 m arena assumed, as in proposal)
v = 0.10; turn90 = 3.0   # s per 90 deg turn in place (estimate, ~30 deg/s)
appr, dep = 24.0, 60.0
prop = 16 / v + appr + dep
corr = (16 + 3 * 1.0) / v + 6 * turn90 + appr + dep
say(f"- Proposal budget: {prop:.0f} s. Adding the 3 x 1.0 m lane changes and 6 x 90 deg turns it omits: {corr:.0f} s "
    f"(margin to 300 s: {300-corr:.0f} s, not 56 s).")
for vv in (0.12, 0.10, 0.08):
    lanes3 = (12 + 2 * 4 / 3) / vv + 4 * turn90 + 15 + 3 * 8 + 3 * 15
    say(f"- v2 plan (15 s start scan, 3 lanes at 1.33 m, 3 approaches x 8 s, 3 deliveries x 15 s) at {vv:.2f} m/s: {lanes3:.0f} s")

# 3) Hip torque and leg speed
for m, Rl in ((3.5, 0.065), (3.5, 0.060), (3.0, 0.055)):
    T = m * 9.81 / 3 * Rl
    say(f"- mass {m} kg, leg R{Rl*1000:.0f}: level-walk peak hip torque {T:.2f} N.m ({T/0.0981:.1f} kg.cm); "
        f"climbing ~2x = {2*T:.2f} N.m ({2*T/0.0981:.1f} kg.cm)")
say("- C-leg R65: advance per revolution is the stride 2R sin(phi/2) = 65 / 92 / 113 mm for a 60 / 90 / 120 deg stance sweep (geometric maximum 2R = 130 mm). "
    "The earlier wheel formula pi*R*0.7 = 143 mm exceeded that maximum and under-stated the leg rpm needed (corrected 2026-11-29).")
say("- Leg rpm needed for 0.10 m/s with 30% slip: 132 rpm (60 deg sweep), 93 rpm (90 deg), 76 rpm (120 deg) as an average over the whole cycle; swing is the limit, see gait_motor.py.")
say("- JGB37-545 12 V table (vendor): 1:90 = 62 rpm no-load, 1:50 = 112 rpm no-load; with a 30% slip model the 1:90 reaches only about 0.04-0.05 m/s and the 1:50 about 0.07-0.09 m/s (gait_motor.py). The 1:90 is too slow.")
(HERE / "checks_out.md").write_text("\n".join(out) + "\n")
