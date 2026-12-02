# SHRAVAN — PoC design spec v2 (handoff)

Robofest Gujarat 6.0, Senior, Application Based Robot, track (b) Humanitarian & Assistive, sub-category ABR-II.
Application R620261731. PoC presentation **18–20 Dec 2026, Regional Science Centre, Bhavnagar**.
Source of truth for the original idea: `SHRAVAN_Ideation_Proposal_Final.pdf` (what was submitted).
This file replaces the proposal wherever they disagree. Every change below is framed to judges as a "Gate 0 finding".

## 1. Mission (track b rules)
- Navigate a rubble zone, identify victims (heat or colour-coded dummies), deliver food/water packs.
- Scoring: 20 per victim identified, 30 per pack delivered, 20 bonus if mission < 5 min.
- Fully autonomous, no remote. Static size ≤ 300 × 300 × 300 mm (workspace may exceed when moving).
- Arena ≥ 4 × 4 m. Unknowns (asked to GUJCOST): boundary type, rubble height, victim count, dummy type, pack size.

## 2. Frozen mechanical decisions
| Item | Value | Why |
|---|---|---|
| Legs | 6 C-legs (RHex style), **radius R = 50 mm** (reach 100), 20 mm wide, glass-fibre/epoxy | 65 mm legs cannot fit 6 in 300 mm without colliding |
| Leg thickness | **3 mm at hip**, constant through mid-arc, taper to ~1.5 mm at toe | hip carries the most bending; 1.25 mm hip would crack |
| Tread | rubber strip along last third of the outer arc (not a tip pad) | the C-leg rolls on its outer arc |
| Hip spacing (same side) | **120 mm** (hips at x = −120, 0, +120), rule: spacing ≥ 2R + 20 | each leg sweeps a full disc of radius 2R |
| Leg planes | **middle legs 25 mm further out** than front/rear (leg width 20 + 5 gap), AND hip spacing ≥ 2R + 20 | simulation: one plane collides (neighbouring legs clip near the hip); outboard middle + 120 mm spacing gives 9 mm clearance to the middle shaft, zero collisions |
| Left/right hips | **directly opposite**, motors face each other (not staggered) | staggering makes the body > 300 mm long |
| **Width problem (open)** | front/rear Rhino pairs end to end need ~203 mm inside the body → overall width ~300–320 mm with the outboard middle legs | options: 15 mm-wide legs (~300, zero margin), a 1:1 gear offset on one motor of each front/rear pair (≤ 300 with margin), or accept ~320 for the PoC and ask GUJCOST |
| Motor | **Robokits Rhino RMCS-5031**: 12 V, 100 rpm, 25 kg·cm continuous, planetary, 9048 CPR quad encoder (5 V), 6 mm D-shaft, 300 g, up to 7.5 A | needs ~10 kg·cm static / ~20 dynamic per hip |
| Motor dimensions | Ø32 gearbox × 38, Ø27.6 motor × 38, encoder 16.5, 3 mm boss Ø20; total 95.5 mm; shaft 12 mm past boss; face mount 4 × M3 on PCD 26 | bolts straight to the wall, cable exits sideways |
| Body | about **284 L × 214 W**, bottom 80 mm above ground, 4 mm walls | |
| Leg orientation | **all 6 legs the same way**: curved side to the rear when toe-down, all rotating forward. Left and right use the same part, flipped over | the C must roll onto its outer arc in stance; a reversed leg stabs with its toe |
| Overall envelope | toe-down: ~315 L (rear legs stick out behind) — **park legs folded flat (chords horizontal) for the static box → 284 L**; width per option A/B/C; height ~280 | do not spend the margins |
| Layers (height from ground) | motors 80–125, pod magazine 125–195, deck (Pi, ESP32, drivers) 195–235, camera mast top ~280 | |
| Pods | 3, tumbler shape ~Ø60 × 80, 100 ml bottle in silicone sleeve, washers at the bottom (CG ~19 mm) | old pod rests on its side; old ballast was too high |
| Pod release | magazine on centreline, slight slope to rear, servo gate, pod falls **out the back** between the rear legs | side chute dropped pods into the legs; clearance (~63 mm walking) too low to drop under the belly |
| Mass target | ~4.0 kg | |

## 2a. Simulation results (MuJoCo, `sim/shravan_sim.py`, 2 Dec 2026)
Model: 4.0 kg box body, six 8-segment flexible C-legs (R 50, glass-fibre stiffness, 3 → 1.5 mm), Rhino torque-speed curve, Buehler gait with PD per hip, C bulge facing backward when standing (`--bulge -1`).
| Terrain | Speed (T = 1.3 s / 1.8 s) | Hip torque typical (RMS) / 95th pct / peak | Result |
|---|---|---|---|
| Flat | 0.22 / 0.16 m/s | 3.5 / 8–9 / 13 kg·cm | walks, no collisions |
| Rubble ≤ 3, 5, 7 cm | 0.16–0.22 m/s | 4–4.4 / 9–10 / 18–39 kg·cm | crosses, pitch up to 15–38° |
| Step 4 and 6 cm | 0.17–0.22 m/s | 3.5–3.8 / 8–9 / 16–20 kg·cm | climbs |
| Step 8 cm, rubble 9 cm | — | — | **flips over** |
| Step 10 cm, rubble 11 cm | — | — | **stuck** |
- Rhino (25 kg·cm continuous) has ample margin: typical load is ~4 kg·cm, mechanical power 3–7 W.
- Practical obstacle limit with an open-loop gait: **~6–7 cm**. Above that needs gait changes (slower, tail/CG shift) — test on hardware.
- Videos: `sim/shravan_rubble5.mp4`, `sim/shravan_step6.mp4`. Simulation is good for comparisons; expect real speed 20–40% different.

## 3. Gait and control
- **Buehler clock**, not constant speed: slow stance (~60° sweep), fast swing (~300°), tripods A = {LF, RM, LR}, B = {RF, LM, RR}.
- PID position control per hip on encoder angle. **Homing**: hall sensor (A3144) + magnet per hip.
- Turning in place: left and right sides run opposite directions. Gentle turns: different stance rates per side.
- Stuck detection: commanded vs measured motion for > 300 ms → stop, wiggle, back off.
- Step ≈ 100 mm per stance. 0.15 m/s ≈ 75 rpm during swing; 100 rpm motor ≈ 0.15 m/s ceiling.

## 4. Electronics
- **ESP32-S3 DevKitC** (keep S3): 6 motors (12 pins), 6 encoders (12 pins; 4 hardware PCNT + 2 interrupt), UART to Pi, I²C (IMU + MCP23017), battery ADC. Watchdog: halt legs if Pi heartbeat lost > 200 ms.
- **MCP23017** for the 6 hall sensors. **Level shifters** (BSS138) for 5 V encoder signals.
- **Raspberry Pi 4/5** (borrow if possible): cameras, detection, state machine, logging, buzzer/LED, servo, break-beam, TCRT5000, VL53L1X XSHUT pins. Pi 5 needs the 22-pin camera cable and an active cooler.
- **Drivers: Cytron MDD10A × 3** (7.5 A motor peaks rule out MDD3A/TB6612/L298N).
- Power: 3S LiPo 2200–3000 mAh × 2 → XT60 → 15–20 A fuse → kill switch → drivers; dedicated 5 V 5 A buck for the Pi; separate small 5 V buck for the servo; battery-voltage divider to ESP32.
- Sensors: MLX90640 **BAA (55°)**, Pi camera OV5647, VL53L1X × 3, BNO055 on the ESP32 (IMUPLUS mode, no magnetometer). Cameras on a mast near the box top, tilted 10–15° down.

## 5. Detection and mission logic
- Detection: a candidate is declared when one cue (heat or colour) passes size/shape/temperature checks across several frames from **two robot positions**. Use both cues when the arena has both. (The proposal's "heat/colour + motion" presets can never fire on inert dummies.)
- On declaring: stop, flash LED, beep, increment visible count.
- Do not re-serve a victim: skip candidates with a fluorescent pod nearby or within ~0.7 m of a remembered victim.
- Navigation: lanes by wall-following (forward ToF at ~250 mm) or boundary line; IMU keeps lanes straight. Do not trust leg odometry.
- State machine: WAIT_START → SWEEP → CONFIRM → ANNOUNCE → APPROACH → DEPLOY → SWEEP … → FINISH (all pods used / sweep done / t ≥ 4:40). Global: STUCK, TIPPED, LOW_BATTERY, PI_LOST. Physical start button; no Wi-Fi control during runs.
- Time budget (recomputed with turns, lane changes, stops): ~300 s at 0.10 m/s; need ~0.12–0.15 m/s and 90° turns in ≤ 4 s for the bonus.

## 6. Software stack
- ESP32: C++ (Arduino/PlatformIO), `ESP32Encoder`. Pi: Python, `picamera2`, OpenCV, MLX90640 driver, `pyserial`. No ROS.
- UART protocol Pi→ESP32 at 20–50 Hz: speed, turn, stop, home, gait parameters; ESP32 replies with status.

## 7. Work split
- **Nayan + Claude:** ordering, MuJoCo simulation (collisions, gait, torque, leg radius 45/48/50), GUJCOST email, slides/PoC document.
- **Rushikesh + Claude:** CAD in code (CadQuery/build123d → STEP/STL/DXF): chassis, motor mounts, leg mandrel R50, pod moulds. ESP32 firmware. Pi software.

## 8. Open items
- Simulation result for leg radius and gait parameters (may move R to 45–48).
- CAD confirmation of the layout margins (coupling and leg-bracket thickness assumed 12 + 20 mm).
- GUJCOST answers (patent/prize release, PoC document, PoC format, arena details, "mission complete", ABR-II acceptance).
- 3D printer access; Pi/charger to borrow; travel date.
