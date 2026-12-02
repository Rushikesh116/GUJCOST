---
title: "SHRAVAN v2.1: fixes and a plan for the 18 December proof of concept"
subtitle: "Written 29 November 2026. 19 days to the PoC."
---

**Tags.** **[V]** verified against a source, **[C]** computed by a script in this folder, **[E]** estimate, **[J]** judgement. Where this note disagrees with `report.md`, this note wins.

# 1. What the official PDF changes

I read `robofest-app-cat.pdf` (3 pages, GUJCOST guidelines) and the Stages and Prizes pages. The portal's Index page shows no dates in its static HTML, so I could not confirm 18 December myself; I'm using your date.

| Fact | Source | What it means for SHRAVAN |
|---|---|---|
| Track (b) scoring is 20 per victim, 30 per aid pack, 20 for finishing under 5 minutes | PDF p.1 [V] | The scoring in your proposal is right. Earlier "unconfirmed" warnings can be dropped. |
| Minimum arena 4 m × 4 m; zones include rubble; navigation aids may include line tracks, colour zones, QR codes, dummy markers | PDF p.2 [V] | Design for at least 4 × 4 m; do not assume walls. |
| General scoring matrix: mission completion up to 60, technical accuracy 20, **innovation 10**, time efficiency 10; penalties −5 to −20 for rule violations or **manual intervention**; qualifying score 60 | PDF p.2 [V] | Innovation is worth at most 10 of 100. The listening pods are worth at most a slice of that. Reliability earns the other 90. Never touch the robot during a run. |
| Robot must be fully autonomous, use vision/sensors/AI, and fit a 30 cm cube **in the static condition**; the workspace may exceed it | PDF p.2 [V] | The 300 mm rule only applies at rest. See §6 for what that allows. |
| Teams must be present and ready to perform their challenge; the committee may pick any team at random; students perform the task and answer questions; mentors are not involved | PDF p.1 [V] | Plan for a **live demo plus questions**, with a video as backup. Everyone on the team must be able to explain the design. |
| PoC stage is "functional prototypes within 1–2 months"; the committee examines the PoC; Rs 2.0 lakh on approval and recommendation. Finale guidelines will be issued "based on the hardware shown at PoC" and may be revised after the PoC | Stages page, PDF p.2 [V] | The PoC needs a **working** robot. The finale rules will come later, so do not over-fit to unknowns now. |
| Still not published: PoC format (live or video), venue, how many victims, rubble spec, who supplies packs, radio rules | [V-absence] | Phone the helpdesk tomorrow (079-23259362). Questions are listed in §7. |

# 2. Fixes made

| # | Fault (from `design_review.md`) | Status | What was done |
|---|---|---|---|
| 1 | Declaration rule can never fire in a single-cue arena | **Fixed in code** | `code/shravan_decision.py`: evidence from heat, colour and a **second independent view** (parallax) replaces "motion or sound". Threshold relaxes after 120 s so an unspent pod is never worth more than a delivered one. 9 tests pass, including one showing the old rule never fires for a static dummy (`python3 -m unittest -v` in `code/`). **You still have to wire it into the behaviour tree.** |
| 2 | Gait speed model wrong, 1:90 motor too slow | **Fixed in the model; your purchase decision needed** | `checks.py` corrected; new `gait_motor.py`. With a slow-stance/fast-swing clock and 30% slip, the 1:90 reaches only 0.04–0.05 m/s, the 1:50 about 0.07–0.09 m/s [C, E]. Details in §3. |
| 3 | 45 pins needed on a classic ESP32 | **Fixed in design** | PCA9685 for the 12 PWM lines, drop per-hip current sensing and Hall index for the PoC. About 24 pins. Pin map in §4. |
| 4 | Leg laminate unproven | **Plan** | Make coupons on day 1 and print TPU/PETG fallback legs in parallel, so the robot can walk even if the glass-fibre legs fail. |
| 5 | Rules unknown | **Partly resolved** | Scoring confirmed; format, arena and pack questions remain (§7). |
| 6 | No mass budget | **Started** | Estimate 3.6 kg (§5). Weigh each part as it arrives. |
| 9 | MPU-6050 yaw drift | **Fixed** | BNO055 back in the BOM (+Rs 1,600). It saves software time too, which matters more now. |
| 10 | 200 ms watchdog, SD corruption | **Spec changed** | Heartbeat ≥ 500 ms from its own process; log to RAM and flush every 2 s; read-only root; use the soft shutdown before the kill switch. Firmware to do. |
| 2/BOM | v2 BOM had pods' electronics, Hall sensors, MPU-6050 | **New BOM `poc21`** | Rs 44,895 (§5). |
| 13–17 | Tiny-AI, budget gaps, IP claim, acoustic demo, ABR-II | **Deferred** | Not on the 19-day path; revisit after the PoC. |

Not touched: faults 7, 8, 11 and 12 (thermal on a moving camera, line-of-sight coverage, sensor limits, pod packaging). They are software and test work that belongs in the schedule below.

# 3. The motor decision (needs you by tomorrow)

The vendor's 12 V table for the JGB37-545-equivalent motor [V-secondary, [listing](https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder)]: **1:50 = 112 rpm no-load, 95 rpm and 4.8 kgf·cm rated; 1:90 = 62 rpm no-load, 52 rpm and 8.5 kgf·cm rated**. Rated power is about 4.6 W per motor either way, so a lower ratio trades torque for speed.

Modelled speed, 3.6 kg, R65 legs, 30% slip (full table in `gait_motor_out.md`) [C, E]:

| motor | 60° sweep | 90° sweep | 120° sweep |
|---|---|---|---|
| 1:90 | 0.024 m/s | 0.038 m/s | 0.052 m/s |
| **1:50** | 0.043 m/s | 0.068 m/s | **0.094 m/s** |
| 1:40 (extrapolated, not vendor data) | 0.054 m/s | 0.085 m/s | 0.117 m/s |
| 1:30 (extrapolated, not vendor data) | 0.072 m/s | 0.114 m/s | 0.115 m/s |

- You need **0.072 m/s or more** to finish the mission model in 300 s (0.078 m/s for the 285 s cut-off).
- A bigger stance sweep gives more stride but a bigger body bob (9, 19 and 32 mm for 60°, 90° and 120°) and higher peak torque. Climbing torque with the 1:50 at 120° is slightly above what the motor gives (1.33 against 1.10 N·m), so steps rely on momentum.
- Lower ratios are faster but have less torque for climbing. The ratio between 1:30 and 1:50 is the real trade.

**Recommendation.** Order **1:50** unless the seller shows you a 12 V 1:30 or 1:40 with a torque–speed curve. Do not wait more than a day, because delivery time is now the schedule. Buy one spare. The speeds above come from a model; the single-leg test on day 4 decides the sweep angle, not this table.

# 4. Pin map for the gait board (classic ESP32) [E, check against your devkit's pinout]

- **Encoders (12, hardware pulse counters on 6 of 8 units):** GPIO 34, 35, 36, 39 (input-only), 32, 33, 25, 26, 27, 14, 13, 4.
- **I2C (BNO055, PCA9685, two VL53L1X):** GPIO 21, 22.
- **UART2 to the Pi:** GPIO 16, 17.
- **Servo:** 18. **Occupancy sensor:** 19. **Break-beam:** 23.
- **PCA9685 OE (hardware motor cut), VL53L1X XSHUT ×2, status LED:** from GPIO 2, 5, 12, 15, which are boot-strapping pins. Check their boot state with the real board, or move the LED/XSHUT onto spare I2C GPIO expander lines.
- **Dropped for the PoC:** per-hip current sense (stall detection comes from encoder speed against command, plus the INA219 on the pack) and Hall index (every run starts with the legs in the parked pose from a jig, which sets zero).
- The BTS7960 boards take R_EN/L_EN tied high; the PCA9685 supplies RPWM/LPWM.

# 5. The PoC build: BOM and mass

**BOM `poc21`: Rs 44,895** (computed by `bom.py`; contingency Rs 5,105 = **10.2%** of the Rs 50,000 seed, **before** anything you already own). Changes against v2: 1:50 motors, + PCA9685 (Rs 250), + BNO055 instead of MPU-6050 (Rs 1,600 more), + spare motor (Rs 1,500), + TPU filament for fallback legs (Rs 900), − Hall sensors, − pod electronics (Rs 2,200). Full table in `bom_tables.md` and `bom.csv` (variant `poc21`). 24,750 of it is still estimates (no live price for motors, drivers, battery).

**Mass [E, typical part weights].** About **3.6 kg**: motors about 1.35 kg, three pods 0.74 kg, chassis 0.35 kg, legs and hubs 0.34 kg, battery 0.23 kg, drivers 0.21 kg, Pi and sensors 0.20 kg, wiring and the rest 0.20 kg (`design_review_checks_out.md`). Keep ≤ 3.8 kg. Pods without electronics weigh the same, so dropping pucks saves money, not mass.

# 6. The 19-day plan (29 Nov to 18 Dec)

**Minimum viable PoC (must have).** The robot (1) walks over a brick/rubble strip by itself, 3 runs out of 5; (2) finds and declares a heat dummy and a colour dummy with the new rule; (3) drops a pod beside one that rights itself; (4) does that in one continuous, hands-off run you have on video. Everything else is a bonus.

| Dates | Work | Done when |
|---|---|---|
| **29–30 Nov** | Decide the motor. Place **all** orders (§5) by noon on the 30th, choosing sellers with 2–3 day delivery. Phone the helpdesk (§7). Print chassis parts and the first set of TPU/PETG legs *now*. Cut glass-cloth coupons and mandrel for the real legs. List what you already own and subtract it from the BOM. | Orders placed, helpdesk answered |
| **1–5 Dec** | Firmware on the ESP32 as parts arrive: encoder counting, PCA9685 PWM, gait clock, 500 ms watchdog. Assemble the mule (six motors, printed legs, no sensors). Break the coupons. Print and cast the pod; run the side-drop test with real water, 20 drops. Set up the Pi (thermal, camera, read-only log). | Mule walks on the floor |
| **6–9 Dec** | **Gate 0 on rubble**: speed, step height, tips per 20 passes, stall events. Choose the sweep angle. Swap in glass-fibre legs only if they are ready and tested; otherwise keep printed legs and document why. | Numbers recorded |
| **8–12 Dec** (in parallel) | Perception on the Pi: spatial-background heat detection, colour detection, `shravan_decision.py` wired in, bang-bang approach. Magazine and chute for **one pod first**, then three. Camera focus fixed at 30–50 cm and tested at the drop distance. | Declares both dummy types on the bench |
| **12–15 Dec** | Integration: sweep → detect → approach → drop → resume, with the time manager. Run 10 full attempts and log every failure. Fix the top three. | One clean full run |
| **16–17 Dec** | Rehearse 10 runs. Record the video. Print the evidence sheet: force–deflection plot if legs were tested, pod righting clip, run log. Questions practice: every team member explains one subsystem. Pack spares: legs, motor, driver, battery, tools. | Video done, bag packed |
| **18 Dec** | PoC. | — |

**Cut list, in this order, if you fall behind:** live map display → Bayesian gait tuning → VL53L5CX → second and third pod (demonstrate one) → glass-fibre legs (use printed) → time-bonus attempt → approach refinement. **Never cut:** walking, detection, one pod drop, the hands-off run.

**Honest risk.** Nineteen days from orders to a working autonomous robot is very tight for six motors, composite or printed legs, a Pi, thermal imaging and a pod mechanism. How feasible it is depends mostly on what you already own and how fast parts arrive, which I cannot see. If a core part is more than 5 days away on 30 November, tell me and we will cut the scope sooner.

# 7. Questions for the helpdesk (079-23259362, helpdesk.robofest@gmail.com)

1. Is the PoC a live demonstration at a venue, or a video/report submission? Where and what time on 18 December?
2. For track (b) at PoC, how many victims, what do the dummies look like (heat pack, colour), and what rubble?
3. Who supplies the "food/water packs", and what size and weight? May we use our own?
4. Are wireless links (a laptop display during the run) allowed?
5. What will the judges score at PoC, and does the 300 mm box apply only at start?
6. Is the patent filing proof needed at the PoC?

# 8. Ideas for the next discussion

- **Bigger legs after the start.** The static box is 300 mm, but the workspace may exceed it. Longer or larger-radius legs raise stride and step height. Worth modelling once the first numbers exist.
- **Visit-first strategy.** Scan, then go straight to the candidates instead of sweeping the whole 4 m arena. It cuts the path from 14.7 m to a few metres and protects the time bonus at low speed.
- **Printed legs as the main path.** Faster to iterate than glass-fibre; the ABR-II case would then rest on TPU toes, silicone pods and the chute. Decide after the coupon test.
- **Fewer motors?** A four-legged or four-motor variant would cut cost and mass but is a different robot; not for 19 days.
- **Tiny AI** and the **pods' electronics** wait until after the PoC. With innovation at 10 points, they are not where the points are.
