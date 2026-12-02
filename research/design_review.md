---
title: "SHRAVAN: faults and drawbacks in the design"
subtitle: "Independent review of the proposal and the v2 design study (29 November 2026)"
---

**How to read this.** Faults are ranked by how much score or schedule they can cost. Tags: **[V]** verified against a source, **[C]** computed here (script `design_review_checks.py`, output in `design_review_checks_out.md`), **[J]** engineering judgement that needs a test, **[E]** estimate from typical values. "In the proposal" means the 30-page PDF; "in v2" means the design study in `report.md`, which already fixed 14 of the proposal's problems. The faults below are the ones **not** yet fixed, plus faults the v2 study itself introduced.

# The five that can sink the entry

## 1. The victim-declaration rule can never fire for a single-cue arena (score gate) [J, from the text]

Proposal §12.5 says motion and sound are only corroborating and "no scoring line depends on them". It then sets two presets that do depend on them:

- Colour-coded dummies only: declare on **form plus one corroborating sign**.
- Thermal dummies only: declare on **heat plus one corroborating sign**.

The only corroborating signs are motion, and sound in Config B. The proposal itself says the arena's dummies are plastic and "respire nothing" (§12.3). A static dummy produces neither. So in an arena that uses one cue, the robot sees the dummy, logs it as a candidate, and never approaches or deploys, because "single-sign detections... do not trigger an approach or a deployment" (§12.5). Pods are only released after a declaration, so **that one rule gates all 20-point victim lines and all 30-point aid lines**. v2 (§4) keeps the same presets and its time manager still says "best remaining *confirmed* candidate".

**Fix.** Make the second sign something a static dummy does provide: a second independent view (after a 20 to 30 cm sideways move the blob keeps its range, size and temperature), plus persistence over time. Treat motion and sound as bonus confidence, never as a requirement. Add a time-decaying threshold: after about 150 s, deliver to the best single-sign candidate. A pod spent on a false positive costs 30 points, but an unspent pod costs 30 points as well.

## 2. The gait-speed model in v2 is geometrically impossible, so the time bonus is at risk [C]

`checks.py` computes leg rpm from `v = rpm × π·R × 0.7`, i.e. 143 mm of advance per revolution for the R65 leg. The geometry in `notes/B-locomotion.md` gives the stride as `2R·sin(φ/2)` per stance sweep φ, which can never exceed 2R = 130 mm even for a 180° sweep. v2 then builds on that, saying "rolling tripod at about 45 to 50 rpm" is enough. Using the stride geometry, speed at 50 rpm is:

| stance sweep | stride | no slip | 30% slip |
|---|---|---|---|
| 60° | 65 mm | 0.054 m/s | 0.038 m/s |
| 90° | 92 mm | 0.077 m/s | 0.054 m/s |
| 120° | 113 mm | 0.094 m/s | 0.066 m/s |

To make 0.10 m/s with 30% slip the legs need 76 to 132 rpm, not 42 to 50. Workstream B's own note already said the average must be about 92 rpm (§ "Required speed"); the v2 text replaced it with the wheel formula.

The mission model in `checks.py` finishes in 300 s only if the robot averages at least **0.072 m/s** (0.078 m/s for the 285 s time-manager cut-off). The chosen motor turns 58 rpm at its 8 kg·cm rated load, which gives about 0.044 to 0.076 m/s once slip is included. So the **20-point bonus is more likely lost than won** with the recommended motor. A second concern [J]: at constant speed, with the two tripods half a cycle apart, each tripod touches the ground only during its stance sweep (60° to 120° of every 180°), so there are moments with no leg support. That is a bouncing gait, which is why RHex uses a slow stance and fast swing, and why the report itself calls body bounce "the real enemy".

**Fix.** Gate 0a must record speed against rpm on a single leg or two-leg rig, not only stall torque. Choose the gearbox ratio after that (a 1:60 / about 100 rpm 545 is the obvious candidate), and re-run the time budget with the measured stride. If speed lands below 0.072 m/s, shorten the path rather than hoping: two lanes plus the start scan, or fewer turns.

## 3. One classic ESP32 does not have enough pins for the six-hip design [C]

v2 moved the gait board from the S3 to a classic ESP32 to get 8 pulse counters. Counting what that board must connect gives **45 pins** (12 PWM for six BTS7960 boards, 12 encoder lines, 6 Hall index, 6 current-sense, I2C, UART to the Pi, servo, occupancy, break-beam, LEDs). A classic ESP32 offers roughly 25 to 28 usable GPIOs, and some are input-only or strapping pins (that count is from memory; the Espressif datasheet is the authority). Two more catches: ESP-NOW needs the Wi-Fi radio, and ADC2 readings fail while Wi-Fi is running, leaving only the ADC1 pins (GPIO 32 to 39) for the six current-sense lines [V, [Espressif ADC docs](https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/adc.html)].

**Fix (any one).** Add a PCA9685 PWM expander (about Rs 200) and an ADS1115 for current sense; or split the work across two cheap MCUs, one per tripod, each driving three hips; or use an RP2040/RP2350, whose PIO blocks decode quadrature and give plenty of pins. Decide before ordering boards.

## 4. The leg is the least proven part and v2 does not test it early enough [J, C]

- The proposal's stiffness uses E = 20 GPa. Room-temperature wet layup without a vacuum bag usually gives noticeably lower stiffness. Deflection scales with 1/E: at 15 GPa the tip deflects 17 mm instead of 12.8 mm, at 12 GPa it is 21 mm, so loaded clearance falls from about 97 mm to about 89 mm [C].
- Mid-arc bending stress is only 36 MPa for level walking [C], but climbing doubles it and landings may triple it (about 71 and 107 MPa). Glass/epoxy fatigue and the **ply drops** where 4 plies step to 2 (a classic delamination site) are the likely failures, and nobody has found published failure data for this leg type (workstream B).
- "Four plies at 2.5 mm" means about 0.6 mm per ply, i.e. heavy woven roving. The BOM cloth reference is a light cloth at Rs 125 to 200 per m². With 200 to 300 gsm cloth, 2.5 mm is closer to 8 to 12 plies.
- The proposal's hip torque margin (2.6×) was computed against the 20 kg·cm figure, and v2 now carries a mass estimate (3.3 kg) that is probably low (fault 6).

**Fix.** Make and break three coupons in the first week (three-point bend, cycle to failure), then build the full legs. This costs under Rs 500 and de-risks the ABR-II evidence wall, which depends on these force-deflection plots.

## 5. The rules you designed against are still unconfirmed, and the schedule has moved [V-absence]

Arena size, rubble type, number of victims and dummy specification, who supplies the packs, the radio rules and the PoC date were never found (notes A, §10). Each one can invalidate a major design choice: pack supply decides whether the pod is allowed at all; more than three victims caps aid points at 90; a radio ban kills the live map and the ESP-NOW demo. The v2 timeline put Gate 0a in 25 Nov to 8 Dec and Gate 0 in 9 to 22 Dec, which means it is **happening now** and the date it depends on is unknown. If the helpdesk email has not gone out, it is the cheapest risk reduction available.

# Serious design faults

## 6. There is no mass budget, and v2's 3.3 kg target looks low [E]

Typical part weights (6 × 545-class motors at about 225 g, 3 pods at about 245 g, battery, six BTS7960 boards at about 35 g, legs, chassis) sum to roughly **3.6 kg**. Pods alone are about 20% of the robot. A 10% heavier robot needs about 10% more hip torque, and the motor choice is already "margin only for short climbs". The BTS7960 is also a physically large board; six of them plus a Pi 5, a three-pod magazine and an escapement in a 240 × 150 × 130 mm body is a packaging problem the study treated only as "check with the gauge frame". **Fix:** weigh each part from its listing or on a scale and keep a running mass table in the repo.

## 7. Thermal detection is described for a static camera but the camera is bouncing [J, V-secondary]

The v2 plan uses "thermal background subtraction → blobs gated by size, temperature and persistence (≥ 5 of 8 frames)". Temporal background subtraction needs a still camera, and a RHex-class body pitches and rolls at the gait frequency. The MLX90640 also builds each frame from two interleaved subpages; vendor and forum reports describe blur on pixels when the subject moves even slightly [[Waveshare wiki](https://www.waveshare.com/wiki/MLX90640-D55_Thermal_Camera), [Melexis datasheet](https://media.melexis.com/-/media/files/documents/datasheets/MLX90640-datasheet-melexis.pdf)]. Noise also rises with refresh rate, so 8 Hz is noisier than the 0.1 K figure quoted at 1 Hz. **Fix:** use a per-frame **spatial** background (local median), gate on sample-and-hold during stance, and measure real detection range at Gate 2 with a heated dummy at the robot's actual camera height (about 15 to 20 cm), not at 1.5 m on paper.

## 8. Coverage assumes clear lines of sight [J]

Lane spacing (1.0 to 1.33 m) comes from the thermal field of view at an assumed 1.5 m range. With the camera at the same height as a 110 mm rubble step, bricks and rebar block the view, so real coverage is a visibility problem, not a distance problem. A victim behind a wall of debris is never seen from the lane. The planner should keep a **seen/unseen grid** (ray-cast on the occupancy map) and send the robot to unseen cells, not just fixed lanes.

## 9. Pose estimate is weaker than the plan assumes [J]

v2 swapped the BNO055 for an MPU-6050 to save about Rs 1,600. The MPU-6050 has no magnetometer or onboard fusion, so yaw is gyro integration, which drifts, and six motors plus gait bounce pollute the accelerometer used for tilt. Leg odometry slips (expected 10 to 30% distance error). The study's answer is "wall-snapping because a boxed arena gives free loop closure", but the arena may be an open marked field. If it has no walls, both the pose and the "return to candidate" logic degrade. **Fix:** keep the BNO055 (or a BMI270/ICM-42688 class part with proper calibration) and treat wall-snapping as a bonus, with a fallback of visual re-acquisition of the candidate by its thermal blob.

## 10. Watchdog and logging are fragile on a Linux Pi [J]

- The 200 ms Pi heartbeat is shorter than typical Python stall times when OpenCV, a Flask map server, py_trees and the logger share one interpreter. A single garbage-collection or SD-write pause halts the legs mid-run. Use ≥ 500 ms, run the heartbeat in its own process, and log every trip.
- The design has a hard kill switch and an append-only log on the SD card. A power cut during a write can corrupt the card on the competition day. Use a read-only root with a separate log partition (or a soft-shutdown button) and `fsync` the log.

## 11. Sensor specs in the study are looser than the datasheets [V]

- The VL53L5CX runs at **15 Hz in 8×8 mode** (60 Hz applies to 4×4) [V, [ST UM2884](https://st.com/resource/en/user_manual/um2884-a-guide-to-using-the-vl53l5cx-multizone-timeofflight-ranging-sensor-with-a-wide-field-of-view-ultra-lite-driver-uld-stmicroelectronics.pdf)]. The architecture calls the ToF layer a "1 kHz reflex"; the sensors give new data tens of milliseconds apart, so the reflex loop is fast but the data are not. "Sample in stance only" at 15 Hz leaves few clean samples per second at about 1 Hz leg rotation.
- The two VL53L1X boards share the default I2C address and need XSHUT pins to be re-addressed; the VL53L5CX uploads firmware at power-up. Put the I2C wiring, pull-ups and noise from six PWM drivers on the design list now.
- The OV5647 camera in v2 (Rs 800) has a manual-focus lens normally set far away, and a rolling shutter. Drop verification happens at 150 to 400 mm, so it needs refocusing by hand (or the autofocus Camera Module 3), and body vibration will smear fast frames [J].

## 12. The pod: the fix is right but new problems appear [J, E]

- v2's three pods are 70 mm capsules. Lying side by side they take 210 of the 240 mm body, before the escapement and frame.
- A roly-poly shape with a hemispherical base **rolls on slopes and rubble**, which is the opposite of what a pod beside a victim should do. The 500 mm acceptance radius and one re-attempt cover it but were not tested.
- The righting calculation assumes fixed ballast and a fixed water centre of gravity. A partly filled pouch sloshes and moves the CG when tilted; test with real water. Steel ballast in a thin shell around the base also shrinks the water space, raising the water's CG slightly.
- The chute only exits on one side, and a boustrophedon sweep reverses direction every lane, so the victim is on the chute side only on alternate passes. The approach controller must be able to circle the victim, which costs time that is not in the budget.

# Smaller or situational problems

13. **The tiny-AI answer needs one correction.** I earlier told you TinyNav ran on an ESP32 at 30 ms. The research found it ran on an **ESP32-P4**, a far stronger chip, so that number does not transfer to an S3 or a classic ESP32. v2 also swapped the S3 for a classic ESP32, which removes the only part that could run vision AI on the microcontroller; the "shadow-mode CNN" on the classic ESP32 has no benchmark. On-MCU vision AI is therefore only possible on a separate S3 or P4 node. For scoring this does not matter (the Pi does the vision); for your goal of "AI inside the microcontroller" it does.
14. **Budget gaps.** 57% of the v2 rupees are estimates and the biggest, six motors at Rs 9,000, has no Indian price. Not in the BOM: the mandatory patent filing, a 3D printer or printing service (1 kg of PETG is cheap but the printing is not if you do not own a printer), vacuum-bagging and casting tools, travel and the PoC video. These could eat the 14% contingency.
15. **The "novelty" claim is thin.** Workstream E ran three patent-oriented searches and could not query the Indian patent office, so "not found" is not "novel". It also found close pieces of prior art: US10254114 (self-righting sensor node), SubT breadcrumb relays, and robot-mounted breathing radar. The combination may still be new, but a professional search should come before the mandatory filing makes claims.
16. **The acoustic innovation does not score and may not work in the arena.** With inert dummies the pods hear nothing, and ESP-NOW at 2.4 GHz in a crowded exhibition hall and through debris is unreliable. v2 keeps pods as optional, which is correct, but then the headline idea is something you demonstrate, not something that earns points. Plan the demo with a team-supplied tapper.
17. **ABR-II classification remains an argument.** Only the silicone pods, chute and toe pads are soft; the legs are a stiff composite. The proposal says it will accept reclassification to ABR-I; get the written answer.

# What I would do first (in order)

1. Fix the declaration rule (fault 1). No hardware needed; it protects the most points.
2. Run the single-leg speed-versus-rpm test on one candidate motor, and re-do the time budget (fault 2).
3. Decide the controller split before ordering boards: a PCA9685 and ADS1115 on the classic ESP32, or two MCUs, or an RP2040 (fault 3).
4. Make three leg coupons and break them (fault 4).
5. Send the helpdesk email, and re-plan the schedule once you have the PoC date (fault 5).
6. Start a mass table and weigh everything (fault 6).

**Not independently checked:** real arena rules, real part weights and Indian prices, the true usable-GPIO count of your exact ESP32 board, and any behaviour that needs the robot built. Faults 7 to 12 are reasoned from how these parts usually behave; they are the likeliest problems, not proven ones.
