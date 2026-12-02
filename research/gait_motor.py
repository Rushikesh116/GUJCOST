# Motor-ratio vs achievable walking speed for an RHex-style C-leg hexapod (Buehler slow-stance / fast-swing clock).
# Run: python3 -I gait_motor.py   (writes gait_motor_out.md)
# Motor data: Chihai GM37-545ABHL (JGB37-545 equivalent) 12 V table, as quoted on the vendor listing
# https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder  (ratio, no-load rpm, rated rpm, rated kgf.cm)
# [secondary source; confirm with the seller's torque-speed curve before buying]. Stall torque is NOT given; the conservative
# estimate scales the 35 kgf.cm figure quoted for the 1:90 gearbox (a gearbox limit, per the listing notes) by ratio/90.
import math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
out = []
def say(s=""): print(s); out.append(s)

R = 0.065          # m, C-leg radius
SLIP = 0.30        # assumed slip loss (estimate; measure at Gate 0)
G = 9.81
motors = {"1:50": (50, 112, 95, 4.8), "1:90": (90, 62, 52, 8.5)}      # from the vendor 12 V table
# Extrapolated (no-load rpm ~ 1/ratio, rated torque ~ ratio) from the 1:50 row; NOT vendor data, only to show the trend.
for r in (40, 30):
    motors[f"1:{r} (extrap.)"] = (r, round(112 * 50 / r), round(95 * 50 / r), round(4.8 * r / 50, 1))
KGF = 0.0980665    # N.m per kgf.cm

def run(mass_kg):
    P = mass_kg * G / 3            # N on each stance leg of a tripod
    say(f"## Mass {mass_kg:.1f} kg, leg R65 mm, slip {int(SLIP*100)}%, tripod load per leg {P:.1f} N")
    say("")
    say("| motor | stance sweep | stride (mm) | swing rpm | stance rpm | stride rate (Hz) | v no slip (m/s) | v with slip (m/s) | level peak torque / available (N.m) | climb (2x) peak / available (N.m) | body bob (mm) |")
    say("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, (ratio, w0, wr, tr) in motors.items():
        tau_s = 35 * ratio / 90 * KGF                        # conservative stall estimate, N.m
        for phi in (60, 90, 120):
            stride = 2 * R * math.sin(math.radians(phi) / 2)
            tau_lvl = P * R * math.sin(math.radians(phi) / 2)  # torque peaks at the ends of the stance sweep
            w_sw = 0.85 * w0                                   # swing speed cap (rpm)
            tw = (360 - phi) / (6 * w_sw)                      # s  (1 rpm = 6 deg/s)
            w_st_max = w0 * (1 - tau_lvl * 1.3 / tau_s)        # fastest stance speed that still gives 1.3x level torque
            ts = max(tw, phi / (6 * max(w_st_max, 1e-6)))      # duty factor >= 0.5: stance time >= swing time
            f = 1 / (ts + tw)
            v = f * stride
            w_st = phi / (6 * ts)
            avail = tau_s * (1 - w_st / w0)
            bob = R * 1000 * (math.sin(math.radians(90)) - math.sin(math.radians(90 - phi / 2)))
            say(f"| {name} (no-load {w0} rpm) | {phi} deg | {stride*1000:.0f} | {w_sw:.0f} | {w_st:.0f} | {f:.2f} | "
                f"{v:.3f} | {v*(1-SLIP):.3f} | {tau_lvl:.2f} / {avail:.2f} | {2*tau_lvl:.2f} / {avail:.2f} | {bob:.0f} |")
    say("")

run(3.6)
say("Minimum speed to finish the checks.py mission model (14.67 m path, 4 turns, scan, approaches, deliveries) in 300 s: 0.072 m/s; in 285 s: 0.078 m/s.")
(HERE / "gait_motor_out.md").write_text("\n".join(out) + "\n")
