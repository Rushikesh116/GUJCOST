# Independent checks behind design_review.md. Run: python3 -I design_review_checks.py
import math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
out = []
def say(s=""): print(s); out.append(s)

R = 65.0  # mm, leg radius
say("## 1. Gait speed: stride per revolution")
say(f"- checks.py assumed advance per revolution = pi*R*0.7 = {math.pi*R*0.7:.0f} mm; the geometric maximum for a C-leg is 2R = {2*R:.0f} mm (notes/B-locomotion.md: stride = 2R sin(phi/2) per stance).")
say("")
say("| leg rpm | stance sweep | stride (mm) | v, no slip (m/s) | v, 30% slip (m/s) |")
say("|---|---|---|---|---|")
for rpm in (45, 50, 58):
    for phi in (60, 90, 120):
        s = 2 * R * math.sin(math.radians(phi) / 2)
        v = rpm / 60 * s / 1000
        say(f"| {rpm} | {phi} deg | {s:.0f} | {v:.3f} | {v*0.7:.3f} |")
say("")
say("rpm needed for 0.10 m/s with 30% slip: " + ", ".join(
    f"{phi} deg sweep -> {0.10/(0.7*2*R*math.sin(math.radians(phi)/2)/1000)*60:.0f} rpm" for phi in (60, 90, 120)))

say("")
say("## 2. Mission time vs real speed (checks.py v2 model: 14.67 m path, 4 turns x 3 s, 15 s scan, 24 s approaches, 45 s deliveries)")
def T(v): return (12 + 2 * 4 / 3) / v + 4 * 3.0 + 15 + 24 + 45
say("| speed (m/s) | mission time (s) |")
say("|---|---|")
for v in (0.12, 0.10, 0.08, 0.07, 0.065, 0.06, 0.05):
    say(f"| {v:.3f} | {T(v):.0f} |")
say(f"- Minimum speed to finish in 300 s: {(12+2*4/3)/(300-96):.3f} m/s; to finish by the 285 s time-manager cut-off: {(12+2*4/3)/(285-96):.3f} m/s.")

say("")
say("## 3. Pins needed on the single classic ESP32 gait board")
need = [("BTS7960 RPWM+LPWM, 6 drivers", 12), ("quadrature encoders A/B, 6 hips", 12), ("Hall index, 6 hips", 6),
        ("BTS7960 IS current sense (ADC1 only while ESP-NOW/WiFi runs)", 6), ("I2C to IMU", 2), ("UART to Pi", 2),
        ("magazine servo", 1), ("occupancy sensor", 1), ("break-beam", 1), ("status LED + kill-sense", 2)]
for n, c in need: say(f"- {n}: {c}")
say(f"- Total: {sum(c for _, c in need)} pins. A classic ESP32 has about 25-28 usable GPIOs (some input-only, some strapping, UART0 used for flashing).")

say("")
say("## 4. Mass budget (typical part weights, estimate; check each listing)")
mass = [("6 x 37 mm 545-class gearmotors @ ~225 g", 1350), ("3 pods @ 245 g (v2 Daruma, water + ballast)", 735),
        ("PETG chassis, magazine, sensor head", 350), ("3S 3000 mAh LiPo", 230), ("6 x BTS7960 modules @ ~35 g", 210),
        ("6 glass-fibre legs + hubs", 340), ("Pi 5 + cooler, camera, thermal, ToFs, ESP32", 200),
        ("wiring, buck, fuse, connectors, servo, chute", 200)]
for n, g in mass: say(f"- {n}: {g} g")
tot = sum(g for _, g in mass)
say(f"- Total about {tot} g against the report's 3,300 g target. Pods alone are {735/tot*100:.0f}% of the robot.")
say(f"- Level-walk hip torque at {tot/1000:.2f} kg, R65: {tot/1000*9.81/3*0.065:.2f} N.m ({tot/1000*9.81/3*0.065/0.0981:.1f} kg.cm); climbing ~2x: {2*tot/1000*9.81/3*0.065/0.0981:.1f} kg.cm.")

say("")
say("## 5. Leg laminate stress and stiffness sensitivity")
M = 11.4 * 0.065 * 1000  # N.mm at mid-arc, proposal's P=11.4 N
Z = 20 * 2.5**2 / 6
say(f"- Mid-arc section modulus Z = b t^2/6 = {Z:.1f} mm^3; static M = {M:.0f} N.mm -> bending stress {M/Z:.0f} MPa; at 2x (climbing) {2*M/Z:.0f} MPa; at 3x (landing/impact) {3*M/Z:.0f} MPa.")
for E in (20, 15, 12):
    k = 0.89 * E / 20
    say(f"- If E = {E} GPa instead of 20: graded stiffness {k:.2f} N/mm, deflection under 11.4 N = {11.4/k:.0f} mm (proposal: 12.8 mm).")
(HERE / "design_review_checks_out.md").write_text("\n".join(out) + "\n")
