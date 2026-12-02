---
title: "SHRAVAN v2: design study for Robofest Gujarat 6.0 (ABR-II, Humanitarian track)"
subtitle: "What to build, how to make every function autonomous, and what it costs"
date: "18 November 2026"
---

**Update 29 November 2026.** The proof of concept is on 18 December 2026. Faults found in review and their fixes are in `design_review.md` and `v2_1_fixes.md`; where they disagree with this study, those two win. The gait-speed model and the motor ratio below were corrected.

**How to read this.** Every claim that matters is tagged. **[V]** means verified, with a source link (a vendor page, a datasheet or paper, or a search-result snippet; snippets are flagged "snippet"). **[E]** means an estimate or calculation. **[J]** means engineering judgement. Prices are in INR and were checked on 2026-11-18. The workstream notes behind this report are in `notes/A–F`. The BOM is `bom.csv`, built and summed by `bom.py`. The design calculations are in `checks.py`, and its output is quoted in §7.

# 1. Executive summary

**Recommendation: build SHRAVAN v2, an evolution of the funded concept, not a new robot.** Keep the six-motor compliant C-leg hexapod, the lateral pod chute and the "aid pack = sentinel pod" idea. Fix the eight things that would actually lose points or credibility:

1. **Hip motors.** The Indian JGB37-520 listings the proposal implicitly relies on are far too weak. They are 1 W-class motors: the 107 rpm version stalls at 3 kg·cm and the 30 rpm version at 8 kg·cm [V, [Probots](https://probots.co.in/jgb37-520-dc12v-107-rpm-miniature-speed-reduction-gear-dc-motor.html)]. Level walking at 3.5 kg needs about 7 kg·cm peak per stance leg, and climbing needs about 14 kg·cm [E, `checks.py`].
   - Use a 37 mm **545-class encoder gearmotor**, but at a **lower ratio than the 1:90**. The 1:90 is only 62–66 rpm no-load and would walk at about 0.04–0.05 m/s; the 1:50 (112 rpm no-load) reaches about 0.07–0.09 m/s [E, `gait_motor.py`, vendor table via [listing](https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder)]. *Corrected 29 Nov 2026; see `v2_1_fixes.md`.*
   - Run a **Buehler slow-stance / fast-swing clock** with a 90–120° stance sweep. The earlier "rolling tripod at 45–50 rpm" used a stride per revolution (143 mm) that the leg geometry cannot give (maximum 130 mm), so it was wrong [E, `gait_motor.py`].
2. **Use a classic ESP32 instead of the ESP32-S3** for the gait board. The S3 has only 4 hardware pulse-counter units; the classic ESP32 has 8 [V, ESP-IDF `soc_caps.h` for [S3](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32s3/include/soc/soc_caps.h) and [ESP32](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h)]. All six encoders then decode in hardware, and the board is cheaper. Add a Hall index per hip (about Rs 25 each) so leg phase is absolute at power-up.
3. **Use drivers that match the motors.** BTS7960 modules (43 A, with an IS current-sense pin) at roughly Rs 314–764 each [V, [Robocraze](https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module)]. The DRV8833 cannot run on a 3S pack (VM max 10.8 V) [V, [TI](https://www.ti.com/document-viewer/DRV8833/datasheet/detailed_description)]. The TB6612 is too small for 545-class stall currents.
4. **Redesign the pod.** As drawn, the v1 pod is **bistable**. On its side its CG sits at 30 mm, lower than the 32 mm upright, so a pod that lands on its side stays there. The v2 pod is a 70 mm "Daruma" capsule: hemispherical base of radius 35 mm, about 90–100 g of steel shot cast into the base, and a domed top. That gives CG/R ≈ 0.55–0.63, so it self-rights [E, `checks.py`].
5. **Add one VL53L5CX 8×8 ToF** (Rs 760 [V, [Robocraze](https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor)]). This is the cheapest "3D". It feeds a 2.5D local height grid and step/hole detection. No lidar is needed to score.
6. **Make the mission time-aware: scan, then visit.** The proposal's 244 s budget leaves out lane changes and turns; with them it is about **292 s**, an 8 s margin [E]. In v2 the robot does a 15 s panoramic scan, then three 1.33 m lanes with early diversion to candidates, under a hard time manager. That gives 218–279 s at 0.12–0.08 m/s [E].
7. **Use classical perception first.** Thermal background subtraction finds blobs; HSV colour segmentation and a persistence gate confirm them. A tiny (<10k-parameter) thermal CNN is added only if false positives demand it. There is no LLM in the control loop.
8. **Give the judges evidence to see.**
   - A live 2D/2.5D map with victims and pods.
   - Per-leg force–deflection plots, which carry the ABR-II proof.
   - A self-righting slow-motion clip.
   - An automatic post-run "rescue report".

**Cost.** v2 comes to **Rs 42,995**, which leaves Rs 7,005 (14.0%) of contingency against the seed. Deferring the second electronics puck until after Gate 4 raises that to 16.2%. The proposal's own BOM actually sums to Rs 45,750 (8.5% contingency), not the stated Rs 43,950. The **Lite** variant costs **Rs 34,085** (31.8% contingency) and the **Pro/Level-II** variant **Rs 63,740**, paid from the Level-II award of Rs 2.0 lakh [V, [portal](https://robofest.gujarat.gov.in/Robofest/PrizeDetails)]. About 57% of the v2 rupees are still estimates. The biggest single estimate is the motors, at Rs 9,000 for six.

**Why this wins [J].**

- It scores every line with mechanisms and code that a 3–4 person team can test gate by gate.
- It keeps the ABR-II case strong: graded composite legs, PU/TPU toes, a soft chute and soft self-righting pods.
- It carries one genuinely uncommon idea. Workstream E found no prior work or patent in which the **aid pack itself is a robot-placed node that persistently hails and listens**. That idea is also the core of a publishable experiment.

**Deviating from the funded concept is the wrong bet [J].**

- The Level-I award and the mandatory patent filing are tied to the SHRAVAN concept [V, [Stages](https://robofest.gujarat.gov.in/Robofest/Stages)].
- Tracks or wheels would lose the ABR-II argument and invite "not what we funded" questions at the PoC cut. Only 15 of 25 Level-I teams per category get Level-II funding [V, [Prize page](https://robofest.gujarat.gov.in/Robofest/PrizeDetails)].
- No workstream found evidence that RHex is unsuitable at this scale. RHex-class robots demonstrate 1–2+ body lengths per second, while the target is 0.4 BL/s [V, [IEEE Spectrum](https://spectrum.ieee.org/minirhex-makes-wigglylegged-unstoppability-tiny-and-affordable)].

**Top risks and what to do now.**

1. **The official track rules could not be found online.** The arena size, rubble, victim count and whether packs are team-supplied are all missing, and the 20/30/20 scoring is not independently confirmed [V-absence, notes A]. Email the helpdesk this week (helpdesk.robofest@gmail.com, 079-23259362 [V](https://robofest.gujarat.gov.in/Robofest/Index)).
2. **The PoC date is unknown.** Secondary sources put the finale in February 2027 [V-secondary, [FPJ](https://www.freepressjournal.in/tech/gujarat-launches-robofest-60-with-5-crore-prize-pool-to-accelerate-ai-robotics-stem-innovation-video)], so the PoC may fall in December–January rather than March. §8 gives both a March plan and a fast-track plan.
3. **Motor torque and speed are the single largest technical risk.** Bench-test two candidate motors before buying six (Gate 0a).
4. **Traction and tip-over on rubble.** These can only be measured, which is why Gate 0 comes first.
5. **Pod packaging.** 70 mm capsules make the magazine longer. Check the 300 mm envelope with the gauge frame.

# 2. The cheapest 3D mapping: verdict

**Verdict [J]: full 3D mapping is not needed to score.** Points come from finding victims, delivering packs and the time bonus. All three need only:

- reliable victim detection;
- local obstacle and step detection;
- a pose estimate good enough to return to a candidate in an arena of a few metres.

The real enemy is the RHex body bounce, not sensor cost. A study of a micro-hexapod carrying a 2D lidar found that gait-induced body motion corrupts the scan and lowers map accuracy [V, [PMC10820142](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10820142/)]. **Sample range sensors only in stance phase, gated on IMU tilt.**

| Rank | Option | Cost (Rs, 2026-11-18) | What it really gives SHRAVAN | Verdict |
|---|---|---|---|---|
| 1 | Existing VL53L1X trio + IMU, gait-gated | 0 extra | Reactive avoidance, wall distances for re-localisation, a coarse 2D grid by yaw sweeps | Baseline, keep |
| 2 | **VL53L5CX 8×8 multizone ToF** | **760** [V, [Robocraze](https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor)]; 1,324 at robu [V-snippet] | 64-zone depth image, 2–400 cm range, ~63° diagonal FoV, up to 60 Hz (fewer Hz at 8×8) [V, [datasheet](https://cdn.sparkfun.com/assets/6/e/3/0/6/vl53l5cx-datasheet.pdf)]. Detects steps, holes, walls and rubble height. Gives a 2.5D height grid when fused with pose | **Recommended: the cheapest real "3D"** |
| 3 | LD19 / D500 2D lidar | 7,550–9,628 [V-snippets, [ThinkRobotics](https://thinkrobotics.com/collections/lidars-online), [robotools](https://robotools.in/shop/sensor/lidar-sensor/ldrobot-dtof-ld19-laser-ranging-sensor-360-omni-directional-lidar-uart-bus-with-12m-range)] | A true 2D SLAM map (Hector/slam_toolbox) when scanned in stance; rubble blocks the scan plane | Pro variant only, for a judge-facing SLAM map |
| 4 | RPLIDAR C1 | 6,681–9,999 [V-snippets, notes C] | Better scan quality than LD19 | Same as 3 |
| 5 | TF-Luna (single point, nodded by servo) | 1,795–3,599 [V-snippets] | A slow 1D scan | Poor value against VL53L5CX |
| 6 | Arducam ToF camera | not sold in India; ~US$50–72 abroad [V, [Pi Hut](https://thepihut.com/products/time-of-flight-camera-for-raspberry-pi)] | 240×180 depth image; ambient-IR sensitive | Import risk; skip |
| 7 | Pi 5 stereo (two CSI cameras) | ~1,500–3,000 for a second camera [E] | Dense depth, but CPU-heavy and blurred by bounce; no Pi 5 SGBM benchmark found | Skip |
| 8 | Monocular depth (Depth Anything V2-S, MiDaS) ± Hailo AI HAT+ | HAT 6,099+GST to 9,455 [V-snippets, [electropi](https://www.electropi.in/official-raspberry-pi-ai-hat-13-tops)] | Relative, not metric, depth; no Pi 5 fps found | Skip |
| 9 | OAK-D Lite / used Kinect v1 | not priced | Heavy (Kinect), costly (OAK-D) | Skip |

**What to build (v2) [J].**

- **Layer 1: a 2D coverage and occupancy grid.** Use 5 cm cells, 80×80 for a 4 m arena, held in numpy on the Pi.
- **Layer 2: a 2.5D height layer** from the forward-down VL53L5CX rows, taken in stance only.
- **Markers:** victim candidates (thermal and colour icons), pod drops, and "unreachable" flags.
- **Pose:** encoder-phase dead-reckoning for distance, IMU yaw for heading, and **wall-snapping** from the side ToFs. A boxed arena makes the walls a free loop closure.
- **Display:** stream it to a browser for judges, and export a PNG plus a CSV victim list after the run. This mirrors the RoboCup Rescue requirement to report victims on a map [V, [NIST RoboCup rules](https://www.nist.gov/system/files/documents/el/isd/Robocup_Rules_2011.pdf)].

**What not to build.**

- No OctoMap, RTAB-Map, ORB-SLAM3 or VIO. No Pi 5 benchmarks were found for any of them [V-absence].
- Visual methods suffer from bounce blur in a small, feature-poor arena [J].
- 2D SLAM CPU figures come from simulation only: Hector about 15% and Cartographer about 80% [V, [PMC9506160](https://pmc.ncbi.nlm.nih.gov/articles/PMC9506160/table/sensors-22-06903-t013)].
- Leg-odometry error on rubble is unmeasured. Expect 10–30% distance error [E] and correct it with the walls.

# 3. The tiny-AI verdict

**The honest answer.** A tiny model can steer a robot.

- **TinyNav** is a quantised 2D CNN of about 23k parameters. It takes 20 depth frames and outputs steering and throttle in about 30 ms. Its abstract reports **no success rates**, and it ran on an ESP32-P4 with a 100×100 ToF sensor, not an S3 [V, [arXiv 2603.11071](https://arxiv.org/abs/2603.11071)].
- **Learning to Seek** is an RL policy that fits in **3 kB** on a Cortex-M4. It reads 4 laser ranges and reaches 94% success in its tests [V, [arXiv 1909.11236](https://arxiv.org/abs/1909.11236v6)].

Both ran on wheeled or flying robots, on smooth floors or in open air. For a 0.1 m/s compliant hexapod on rubble, with a 5-minute scored run and about 3–4 months of build time, **a learned navigation policy should not be in charge of a scored run [J].** The reliable stack is classical:

- a clock-driven gait;
- ToF reflexes on the MCU;
- a behaviour tree on the Pi;
- thresholded thermal and colour detectors.

Tiny models earn their place in three narrow jobs. "AI that thinks" belongs in the demo as **shadow-mode** research, not as the pilot.

| Function | Use a tiny model? | Model / params | Inputs → outputs | Runs on | Latency (source) | Training data | Verdict |
|---|---|---|---|---|---|---|---|
| Gait | No NN; **Bayesian optimisation of 4–5 clock parameters** | GP surrogate (scikit-optimize) | Period, duty, phase offset, sweep → distance per 10 s minus roll/pitch variance | Laptop + robot | Minutes per trial | 20–40 trials on a rubble strip. The precedent is Cully et al.: a 36-parameter hexapod tuned in about 12–15 trials [V, via [arXiv 1805.02732](https://arxiv.org/pdf/1805.02732)] | **Do it**: cheap, real "learning on hardware" |
| Heat-victim detection | Threshold first; CNN optional | <10k-param CNN + background subtraction | 32×24 thermal → victim / not + bearing | Pi 5 (or ESP32) | 46–87 ms on STM32F7/F4 [V, [arXiv 2212.08415](https://arxiv.org/pdf/2212.08415)]; well under 5 ms on Pi [E] | 2–5k frames recorded at robot height with distractors (lamps, hot motors, people) | **Optional upgrade** if false positives exceed the threshold |
| Colour-dummy detection | HSV first; YOLO only if venue lighting breaks HSV | YOLO11n/26n NCNN at 320 px | RGB → boxes | Pi 5 | 67 ms at 640 px (NCNN) [V, [Ultralytics](https://docs.ultralytics.com/guides/raspberry-pi/)]; ~3–4× faster at 320 [E] | 300 venue images | Fallback only |
| Pod tap/voice detection | Energy/onset detector; optional ~10k 1D-CNN | Log-mel 1D-CNN | Mic → event | ESP32-C3 | Not benchmarked [E 10–100 ms] | 1–2 h of recordings through rubble | Hybrid. ESP-SR MultiNet needs an S3, not a C3 [V, [esp-sr](https://raw.githubusercontent.com/espressif/esp-sr/HEAD/README.md)] |
| Obstacle steering | Classical (vector-field histogram on 8×8 ToF); TinyNav-style CNN in **shadow mode** | ~23k-param CNN | 8×8 ToF window → steer | ESP32 | ~30 ms claimed on P4 [V]. The S3 runs person detection in 54 ms with ESP-NN [V, [esp-tflite-micro](https://components.espressif.com/components/espressif/esp-tflite-micro)] | Teleop + autonomous logs | Research stretch; log its agreement with the classical controller |
| Mission logic, coverage, approach, drop verification | No | Behaviour tree (py_trees), boustrophedon/frontier on a grid | — | Pi 5 | ms | — | Classical wins |
| LLM / VLM | **Nowhere in the loop** | Gemma 3 270M (~22 tok/s), Gemma 3 1B (~10–11.5 tok/s), Qwen2.5-1.5B (~10 tok/s) on Pi 5 [V-secondary, [Stratosphere](https://stratospherelinuxips.readthedocs.io/en/develop/immune/research_rpi_llm_performance.html), [blog](https://www.kunalganglani.com/blog/gemma-3-raspberry-pi-5-benchmark.md)] | JSON log → prose | Pi 5, after the run | 7–12 s prefill for a 300-token prompt [E] | none | Use only for the post-run report, and write a template version first |

**The power/latency budget is trivial for all of the recommended uses [E].** The heavy cost of AI here is the **data**, so start logging thermal and ToF frames from day one of Gate 1.

# 4. Full autonomy plan

**The design invariant** carries over from the proposal: no state may exist whose only exit is human intervention. Every action node has a timeout and a failure branch.

| Mission function | Sensor(s) | Algorithm | Compute | Failure mode → response | Test gate |
|---|---|---|---|---|---|
| Start | Start button / start-zone light, IMU | Pre-run self-test: encoders and Hall index on all hips, ToF/thermal/camera heartbeat, battery > 11.4 V, pods staged. Zero-rate gyro calibration for 2 s | ESP32 + Pi | Self-test fails → LED code, refuse to start (setup time, not run time) | G1 |
| Localisation | Encoders (phase), IMU yaw, side ToF, VL53L5CX | Phase dead-reckoning × slip factor; yaw from gyro; wall-snapping when a side ToF sees a wall within 1.2 m | Pi 5 Hz | Slip (IMU yaw ≠ commanded) → widen lanes, trust walls, mark pose "low confidence" | G1 |
| Exploration / coverage | Thermal, camera, ToF | **Scan, then visit.** A 360° panoramic scan at the start (~15 s), then three lanes at 1.33 m spacing, diverting to candidates on detection. The remaining time can go to frontier cells (BFS on the grid) | Pi | Arena larger than assumed → planner limited by time-to-go, not by coverage | G2/G6 |
| Obstacle handling | VL53L5CX (forward-down), forward ToF, motor current | Reflex stop < 150 mm; vector-field-histogram turn; step/hole classification from 8×8 rows; current spike → stall branch | ESP32 1 kHz reflex + Pi | Head-on block → turn 45°, advance 400 mm, re-acquire (as in the proposal); 2 failures → mark unreachable | G1/G3 |
| Victim detection | MLX90640, RGB | Thermal background subtraction → blobs gated by size, temperature and persistence (≥5 of 8 frames). HSV segmentation in the projected ROI. Calibrate the colour set and thermal threshold at scrutineering (preset file) | Pi 8–15 Hz | Lamps, spectators, sunlit rubble → shape, size and persistence gates; optional thermal CNN | G2 |
| Victim confirmation | Same + stop | **Stop 1 s and confirm** (no bounce or blur). Uses the declaration presets (heat+form / form+motion / heat+motion). Single-sign candidates are logged only | Pi | False positive would waste a pod → two-sign rule; a candidate list with confidence | G2 |
| Approach | Camera bearing, chute-side ToF | Bang-bang bearing control at the gait clock: < 8° advance 2 s, else turn ≤ 1.5 s. Halt when the victim is abeam at 150 ± 100 mm | Pi → ESP32 | No convergence in 20 s → unreachable, resume | G3 |
| Deployment | Occupancy sensor, break-beam, servo | Staged check → escapement → break-beam pulse; four-way outcome table (proposal §13.3). **v2: chute exit ≥ 160 mm off the centreline** so the legs cannot strike the pod; pivot away before walking | ESP32 | Jam → retry once; empty → suppress | G4 |
| Drop verification | RGB (turn ~90°), pod LED (Config B) | Fluorescent band by HSV, or LED blink at a known frequency; s ≈ d·tanθ with the **actual** standoff (fix the 150 vs 400 mm inconsistency) | Pi | Rolled away > 500 mm → one re-attempt if a pod remains | G5 |
| Tip / stuck recovery | IMU, currents, encoders | Desynchronised wiggle; full-rotation righting; reverse along odometry; 5-leg crawl if a hip fails | ESP32 | Righting is not proven at 3.5 kg with ~1 N·m hips [J], so test at Gate 0 | G0/G1 |
| Time management (5-min bonus) | Clock | BT time manager: by T = 200 s, go straight to the best remaining confirmed candidate. By **T = 285 s**, stop and run mission-end | Pi | Overrun → loses only the 20-pt bonus, never a delivered pod | G6 |
| Mission end | — | Stop the legs in a stable stance; write the victim/pod list, map PNG and log hash; LED "done" | Pi + ESP32 | Confirm with organisers what "complete" means (exit zone? all packs?) | G6 |
| Logging / self-diagnosis | All | Append-only log (frames, evidence scores, commands and their verification); per-run health summary of currents, temperatures, slip and false positives | Pi SD | SD full → ring buffer | every gate |
| Safety watchdog | Pi heartbeat | ESP32 halts all legs if the heartbeat is missing for > 200 ms; tested by cutting Pi power mid-run (proposal §13.5) | ESP32 | — | G1 |
| Persistent sensing (innovation) | Pod mic, speaker, LED | 60 s hail-and-listen cycle; ESP-NOW reports to the robot; pods can relay for each other (breadcrumbs) | ESP32-C3 | Pod silent → aid points stand; logged | G4/G6 |

```{=html}
<figure class="svgfig"><svg viewBox="0 0 960 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="SHRAVAN v2 layered control architecture" font-family="Helvetica, Arial, sans-serif" font-size="13">
<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#444"/></marker></defs>
<rect x="190" y="20" width="560" height="95" rx="10" fill="#e8f0fe" stroke="#3b6fd8"/>
<text x="205" y="42" font-weight="bold" fill="#1f3f8a">L3 STRATEGIC: Raspberry Pi 5, ~1 Hz</text>
<text x="205" y="64">Mission behaviour tree (py_trees) · time manager (T_end = 285 s)</text>
<text x="205" y="84">Scan-then-visit planner · victim list and pod allocation · frontier on grid</text>
<text x="205" y="104">Post-run rescue report (template; optional tiny LLM, off-loop)</text>
<rect x="190" y="150" width="560" height="120" rx="10" fill="#e7f6ec" stroke="#2f9e57"/>
<text x="205" y="172" font-weight="bold" fill="#1d6b3a">L2 TACTICAL: Raspberry Pi 5, 5–15 Hz</text>
<text x="205" y="194">Perception: thermal background subtraction + blob gates · HSV colour · fusion presets</text>
<text x="205" y="214">(optional &lt;10k-param thermal CNN) · drop verification (band / LED blink)</text>
<text x="205" y="234">2D occupancy + 2.5D height grid · pose = encoder phase + IMU yaw + wall snap</text>
<text x="205" y="254">Approach controller (bang-bang bearing at the gait clock) · logging · live map UI</text>
<rect x="190" y="305" width="560" height="120" rx="10" fill="#fff4e0" stroke="#d98b00"/>
<text x="205" y="327" font-weight="bold" fill="#8a5600">L1 REFLEX: classic ESP32, 1 kHz</text>
<text x="205" y="349">Gait clock + phase lock (6 encoders on 8 PCNT units, Hall index per hip)</text>
<text x="205" y="369">Current limits / stall detect (BTS7960 IS pins) · ToF emergency stop</text>
<text x="205" y="389">Tip detection, wiggle and righting · Pi heartbeat watchdog (200 ms) · safe stance</text>
<text x="205" y="409">ESP-NOW sink for pod reports · (shadow-mode TinyNav-style CNN, research only)</text>
<rect x="190" y="460" width="560" height="80" rx="10" fill="#f3e8fd" stroke="#8e44c9"/>
<text x="205" y="482" font-weight="bold" fill="#5b2a86">L0 PASSIVE COMPLIANCE (ABR-II): no software</text>
<text x="205" y="504">Graded glass-fibre C-legs (±45° outer plies) · PU/TPU toe pads · soft chute</text>
<text x="205" y="524">Daruma pods: self-righting by geometry + ballast · water = aid + damper</text>
<rect x="15" y="150" width="150" height="275" rx="10" fill="#f5f5f5" stroke="#888"/>
<text x="27" y="172" font-weight="bold">SENSORS</text>
<text x="27" y="196">MLX90640 thermal</text><text x="27" y="218">5 MP camera</text><text x="27" y="240">VL53L5CX 8×8 ToF</text>
<text x="27" y="262">2× VL53L1X</text><text x="27" y="284">MPU-6050 IMU</text><text x="27" y="306">6 encoders + Hall</text>
<text x="27" y="328">motor currents</text><text x="27" y="350">break-beam, occupancy</text><text x="27" y="372">INA219 battery</text>
<rect x="785" y="305" width="160" height="120" rx="10" fill="#fdecea" stroke="#c0392b"/>
<text x="797" y="327" font-weight="bold" fill="#8e2a1f">SENTINEL PODS</text>
<text x="797" y="349">ESP32-C3 + mic</text><text x="797" y="369">speaker, LED beacon</text><text x="797" y="389">hail-and-listen 60 s</text><text x="797" y="409">relay = breadcrumbs</text>
<line x1="470" y1="115" x2="470" y2="148" stroke="#444" stroke-width="1.6" marker-end="url(#ar)"/>
<text x="480" y="137" font-size="11">goals, presets</text>
<line x1="430" y1="270" x2="430" y2="303" stroke="#444" stroke-width="1.6" marker-end="url(#ar)"/>
<text x="300" y="292" font-size="11">gait cmd (f, Δf, mode), heartbeat</text>
<line x1="520" y1="303" x2="520" y2="272" stroke="#444" stroke-width="1.6" marker-end="url(#ar)"/>
<text x="530" y="292" font-size="11">phase, currents, IMU, ToF, faults</text>
<line x1="783" y1="365" x2="752" y2="365" stroke="#444" stroke-width="1.6" marker-end="url(#ar)"/>
<text x="752" y="450" font-size="11">ESP-NOW</text>
<line x1="165" y1="230" x2="188" y2="230" stroke="#444" stroke-width="1.6" marker-end="url(#ar)"/>
<line x1="165" y1="360" x2="188" y2="360" stroke="#444" stroke-width="1.6" marker-end="url(#ar)"/>
</svg><figcaption>Figure 1. SHRAVAN v2 layered control. Each layer can stop the one above it. The ESP32 enforces the safe state without the Pi. Compliance (L0) does the terrain adaptation that would otherwise need software.</figcaption></figure>
```


# 5. Recommended architecture: SHRAVAN v2, plus two variants

**SHRAVAN v2 (recommended for the PoC).**

- **Mobility.** Six JGB37-545-class 12 V Hall-encoder gearmotors (1:50-class, 112 rpm no-load; not the 1:90), each driven by a BTS7960 with current sense.
  - Buehler slow-stance / fast-swing clock, 90–120° stance sweep, tuned on the rubble strip (Bayesian optimisation if time allows).
  - Glass-fibre graded C-legs: build both R55 and R65 sets and choose at Gate 0; ±45° outer plies, following the 6.5 kg RHex-style study [V, [PMC4808748](https://pmc.ncbi.nlm.nih.gov/articles/PMC4808748)].
  - PU/TPU toe pads and a TPU front bumper skirt.
  - Target mass ≤ 3.3 kg with a 3S 2200–3000 mAh pack.
- **Compute.**
  - A Raspberry Pi 5 2 GB is plenty: no LLM in the loop, and YOLO is optional.
  - A classic ESP32 runs the gait, reflexes, watchdog and ESP-NOW.
- **Sensing.** MLX90640 55°, 5 MP camera, VL53L5CX forward-down, 2× VL53L1X (chute side and off side), MPU-6050, Hall index ×6, INA219, break-beam and occupancy sensors.
- **Aid and innovation.**
  - Three 70 mm Daruma pods with 100 ml water and steel-shot ballast.
  - Two Config-B pucks: ESP32-C3, INMP441, MAX98357A, speaker, LED.
  - The chute exit is moved outside the leg sweep.
- **Software.** As in §4: a py_trees behaviour tree, numpy grids, OpenCV HSV, thermal blobs, a Flask/websocket map UI and JSON logs.

**SHRAVAN Lite (ultra-low-cost, still competitive).**

- **Same:** mechanics, motors and drivers. These cannot be cut without losing mobility.
- **Cheaper:** a Pi Zero 2 W and VL53L0X rangers.
- **No VL53L5CX:** it uses a 2D grid only.
- **Pods:** Config A only (water + ballast, fluorescent band).
- **Kept:** the MLX90640, because heat-dummy detection range is worth 20 points per victim.
- **Lost:** the live persistent-sensing demo and YOLO headroom.

**SHRAVAN Pro (Level-II / stretch).**

- **Upgrades:** v2 plus a Pi 5 4 GB, Camera Module 3, BNO055, a second VL53L5CX, and a D500/LD19 lidar for a stationary-scan SLAM map.
- **Pods:** four pods with four pucks, one carrying an HLK-LD2410C presence radar as a demo.
- **Research and spares:** a paper test bed (Poisson tapper) and spare motors and driver.
- **Funding:** it is designed to be paid from the Level-II Rs 2.0 lakh.

**BOM status codes.**

- **V:** a price verified on a vendor page or search snippet.
- **P:** the proposal's own estimate, kept.
- **E:** a new estimate; no live Indian price was found.

All totals below are computed by `bom.py` (run with `python3 -I`), not hand-added.


**V2 — total Rs 42,995; contingency against the Rs 50,000 seed: Rs 7,005 (14.0%). Verified prices Rs 12,345 · proposal estimates Rs 6,000 · new estimates Rs 24,650.**

| Item | Qty | Unit (Rs) | Line (Rs) | Status | Source / note |
|---|---:|---:|---:|:---:|---|
| Raspberry Pi 5, 2 GB | 1 | 6,800 | 6,800 | V | [link](https://thinkrobotics.com/blogs/product-reviews-buying-guides/raspberry-pi-5-price-india-complete-cost-analysis-and-buying-guide) (search snippet of ThinkRobotics listing: 2 GB Rs 6,800, 4 GB Rs 7,800) |
| microSD 32 GB A1 | 1 | 350 | 350 | E | - |
| Pi 5 active cooler | 1 | 450 | 450 | E | - |
| 5 V 5 A buck converter for Pi | 1 | 450 | 450 | E | - |
| ESP32-WROOM-32 DevKit (classic ESP32: 8 PCNT units = 6 encoders in hardware) | 1 | 400 | 400 | E | PCNT count: [link](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h) |
| 12 V JGB37-545/GM37-545 gearmotor with Hall AB encoder, 1:50 (112 rpm no-load, 95 rpm / 4.8 kgf.cm rated); lower ratio (1:30-1:40) if the seller has a 12 V one; NOT the 1:90 | 6 | 1,500 | 9,000 | E | vendor 12 V table: [link](https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder) (spec only; no Indian price found) |
| BTS7960 motor driver module (43 A, IS current-sense pin), one per motor | 6 | 400 | 2,400 | E | range Rs 314-764: [link](https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module) |
| MLX90640 32x24 thermal, 55 deg (7Semi breakout) | 1 | 4,585 | 4,585 | V | [link](https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible) (Probots Rs 4,799) |
| 5 MP OV5647 camera + Pi 5 22-pin FFC cable | 1 | 800 | 800 | E | - |
| VL53L5CX 8x8 multizone ToF (forward-down) | 1 | 760 | 760 | V | [link](https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor) |
| VL53L1X ToF (chute side + off side) | 2 | 400 | 800 | P | proposal line 8 (Rs 1,200 for 3) |
| MPU-6050 IMU (gyro yaw + tilt, Madgwick on ESP32) | 1 | 200 | 200 | E | - |
| Hall index sensor + magnet per hip (absolute leg phase) | 6 | 25 | 150 | E | - |
| INA219 battery voltage/current monitor | 1 | 200 | 200 | V | range Rs 119-289: [link](https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html) |
| Magazine servo, chute hardware, break-beam pair | 1 | 800 | 800 | P | proposal line 9 |
| Magazine occupancy sensor + wiring | 1 | 200 | 200 | P | proposal line 10 |
| LiPo 3S 2200-3000 mAh 25C+ | 1 | 2,000 | 2,000 | E | - |
| LiPo balance charger | 1 | 800 | 800 | E | - |
| Distribution board, fuse, XT60, kill switch, wiring | 1 | 1,500 | 1,500 | P | proposal line 13 less the separate 5 A buck |
| Glass cloth, epoxy, PETG mandrels (R55 and R65 leg sets) | 1 | 1,500 | 1,500 | P | proposal line 14; cloth Rs 125-200/m2: [link](https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials) |
| Silicone (pod skins) + TPU 95A (toe pads, chute, bumper) | 1 | 1,600 | 1,600 | E | proposal had Rs 2,000 silicone+PU |
| PETG filament 1 kg | 1 | 1,200 | 1,200 | P | proposal line 16 |
| Aluminium/printed hubs, D-shaft couplers, fasteners | 1 | 1,300 | 1,300 | E | proposal had Rs 1,500 |
| Pod shell (Daruma capsule) + steel-shot ballast + 100 ml water pouch | 3 | 150 | 450 | E | - |
| Pod electronics puck: ESP32-C3, INMP441 mic, MAX98357A amp, speaker, LED, 500 mAh LiPo, TP4056 | 2 | 1,100 | 2,200 | E | - |
| Test arena: bricks, plywood step field, heat packs, colour dummies | 1 | 600 | 600 | E | - |
| Consumables and small spares | 1 | 1,500 | 1,500 | E | proposal had Rs 4,000 |

**LITE — total Rs 34,085; contingency against the Rs 50,000 seed: Rs 15,915 (31.8%). Verified prices Rs 4,585 · proposal estimates Rs 5,200 · new estimates Rs 24,300.**

| Item | Qty | Unit (Rs) | Line (Rs) | Status | Source / note |
|---|---:|---:|---:|:---:|---|
| Raspberry Pi Zero 2 W | 1 | 1,900 | 1,900 | E | no live price fetched |
| microSD 32 GB A1 | 1 | 350 | 350 | E | - |
| 5 V 3 A buck converter | 1 | 250 | 250 | E | - |
| ESP32-WROOM-32 DevKit (classic ESP32: 8 PCNT units = 6 encoders in hardware) | 1 | 400 | 400 | E | PCNT count: [link](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h) |
| 12 V JGB37-545/GM37-545 gearmotor with Hall AB encoder, 1:50 (112 rpm no-load, 95 rpm / 4.8 kgf.cm rated); lower ratio (1:30-1:40) if the seller has a 12 V one; NOT the 1:90 | 6 | 1,500 | 9,000 | E | vendor 12 V table: [link](https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder) (spec only; no Indian price found) |
| BTS7960 motor driver module (43 A, IS current-sense pin), one per motor | 6 | 400 | 2,400 | E | range Rs 314-764: [link](https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module) |
| MLX90640 32x24 thermal, 55 deg (7Semi breakout) | 1 | 4,585 | 4,585 | V | [link](https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible) (Probots Rs 4,799) |
| 5 MP OV5647 camera + Pi 5 22-pin FFC cable | 1 | 800 | 800 | E | - |
| VL53L0X ToF (2 m) | 3 | 200 | 600 | E | - |
| MPU-6050 IMU (gyro yaw + tilt, Madgwick on ESP32) | 1 | 200 | 200 | E | - |
| Hall index sensor + magnet per hip (absolute leg phase) | 6 | 25 | 150 | E | - |
| Magazine servo, chute hardware, break-beam pair | 1 | 800 | 800 | P | proposal line 9 |
| Magazine occupancy sensor + wiring | 1 | 200 | 200 | P | proposal line 10 |
| LiPo 3S 2200-3000 mAh 25C+ | 1 | 2,000 | 2,000 | E | - |
| LiPo balance charger | 1 | 800 | 800 | E | - |
| Distribution board, fuse, XT60, kill switch, wiring | 1 | 1,500 | 1,500 | P | proposal line 13 less the separate 5 A buck |
| Glass cloth, epoxy, PETG mandrels (R55 and R65 leg sets) | 1 | 1,500 | 1,500 | P | proposal line 14; cloth Rs 125-200/m2: [link](https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials) |
| Silicone (pod skins) + TPU 95A (toe pads, chute, bumper) | 1 | 1,600 | 1,600 | E | proposal had Rs 2,000 silicone+PU |
| PETG filament 1 kg | 1 | 1,200 | 1,200 | P | proposal line 16 |
| Aluminium/printed hubs, D-shaft couplers, fasteners | 1 | 1,300 | 1,300 | E | proposal had Rs 1,500 |
| Pod shell (Daruma capsule) + steel-shot ballast + 100 ml water pouch | 3 | 150 | 450 | E | - |
| Test arena: bricks, plywood step field, heat packs, colour dummies | 1 | 600 | 600 | E | - |
| Consumables and small spares | 1 | 1,500 | 1,500 | E | proposal had Rs 4,000 |

**PRO — total Rs 63,740; contingency against the Rs 50,000 seed: Rs -13,740 (-27.5%). Verified prices Rs 22,240 · proposal estimates Rs 7,800 · new estimates Rs 33,700.**

| Item | Qty | Unit (Rs) | Line (Rs) | Status | Source / note |
|---|---:|---:|---:|:---:|---|
| microSD 32 GB A1 | 1 | 350 | 350 | E | - |
| Pi 5 active cooler | 1 | 450 | 450 | E | - |
| 5 V 5 A buck converter for Pi | 1 | 450 | 450 | E | - |
| ESP32-WROOM-32 DevKit (classic ESP32: 8 PCNT units = 6 encoders in hardware) | 1 | 400 | 400 | E | PCNT count: [link](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h) |
| 12 V JGB37-545/GM37-545 gearmotor with Hall AB encoder, 1:50 (112 rpm no-load, 95 rpm / 4.8 kgf.cm rated); lower ratio (1:30-1:40) if the seller has a 12 V one; NOT the 1:90 | 6 | 1,500 | 9,000 | E | vendor 12 V table: [link](https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder) (spec only; no Indian price found) |
| BTS7960 motor driver module (43 A, IS current-sense pin), one per motor | 6 | 400 | 2,400 | E | range Rs 314-764: [link](https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module) |
| MLX90640 32x24 thermal, 55 deg (7Semi breakout) | 1 | 4,585 | 4,585 | V | [link](https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible) (Probots Rs 4,799) |
| VL53L5CX 8x8 multizone ToF (forward-down) | 1 | 760 | 760 | V | [link](https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor) |
| VL53L1X ToF (chute side + off side) | 2 | 400 | 800 | P | proposal line 8 (Rs 1,200 for 3) |
| Hall index sensor + magnet per hip (absolute leg phase) | 6 | 25 | 150 | E | - |
| INA219 battery voltage/current monitor | 1 | 200 | 200 | V | range Rs 119-289: [link](https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html) |
| Magazine servo, chute hardware, break-beam pair | 1 | 800 | 800 | P | proposal line 9 |
| Magazine occupancy sensor + wiring | 1 | 200 | 200 | P | proposal line 10 |
| LiPo 3S 2200-3000 mAh 25C+ | 1 | 2,000 | 2,000 | E | - |
| LiPo balance charger | 1 | 800 | 800 | E | - |
| Distribution board, fuse, XT60, kill switch, wiring | 1 | 1,500 | 1,500 | P | proposal line 13 less the separate 5 A buck |
| Glass cloth, epoxy, PETG mandrels (R55 and R65 leg sets) | 1 | 1,500 | 1,500 | P | proposal line 14; cloth Rs 125-200/m2: [link](https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials) |
| Silicone (pod skins) + TPU 95A (toe pads, chute, bumper) | 1 | 1,600 | 1,600 | E | proposal had Rs 2,000 silicone+PU |
| PETG filament 1 kg | 1 | 1,200 | 1,200 | P | proposal line 16 |
| Aluminium/printed hubs, D-shaft couplers, fasteners | 1 | 1,300 | 1,300 | E | proposal had Rs 1,500 |
| Test arena: bricks, plywood step field, heat packs, colour dummies | 1 | 600 | 600 | E | - |
| Consumables and small spares | 1 | 1,500 | 1,500 | E | proposal had Rs 4,000 |
| Raspberry Pi 5, 4 GB | 1 | 7,800 | 7,800 | V | same ThinkRobotics snippet |
| Raspberry Pi Camera Module 3 + FFC cable | 1 | 2,800 | 2,800 | E | - |
| BNO055 IMU | 1 | 1,800 | 1,800 | P | proposal line 7 |
| Pod electronics puck: ESP32-C3, INMP441 mic, MAX98357A amp, speaker, LED, 500 mAh LiPo, TP4056 | 4 | 1,100 | 4,400 | E | - |
| Pod shell (Daruma capsule) + steel-shot ballast + 100 ml water pouch | 4 | 150 | 600 | E | - |
| LDROBOT D500/LD19 2D lidar kit (SLAM demo) | 1 | 7,550 | 7,550 | V | [link](https://thinkrobotics.com/collections/lidars-online) (Rs 7,549.99, snippet) |
| VL53L5CX 8x8 multizone ToF (forward-down) | 1 | 760 | 760 | V | [link](https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor) |
| HLK-LD2410C 24 GHz presence radar (one pod, demo) | 1 | 585 | 585 | V | [link](https://probots.co.in/hlk-ld2410c-24ghz-mmwave-human-presence-sensor-bluetooth.html) (Rs 495 + GST) |
| Paper test bed: solenoid tapper + MOSFET + ESP32 + speaker + rubble box | 1 | 1,500 | 1,500 | E | - |
| Spare gearmotor | 2 | 1,500 | 3,000 | E | as motor line |
| Spare driver | 1 | 400 | 400 | E | as driver line |

**POC21 — total Rs 44,895; contingency against the Rs 50,000 seed: Rs 5,105 (10.2%). Verified prices Rs 12,345 · proposal estimates Rs 7,800 · new estimates Rs 24,750.**

| Item | Qty | Unit (Rs) | Line (Rs) | Status | Source / note |
|---|---:|---:|---:|:---:|---|
| Raspberry Pi 5, 2 GB | 1 | 6,800 | 6,800 | V | [link](https://thinkrobotics.com/blogs/product-reviews-buying-guides/raspberry-pi-5-price-india-complete-cost-analysis-and-buying-guide) (search snippet of ThinkRobotics listing: 2 GB Rs 6,800, 4 GB Rs 7,800) |
| microSD 32 GB A1 | 1 | 350 | 350 | E | - |
| Pi 5 active cooler | 1 | 450 | 450 | E | - |
| 5 V 5 A buck converter for Pi | 1 | 450 | 450 | E | - |
| ESP32-WROOM-32 DevKit (classic ESP32: 8 PCNT units = 6 encoders in hardware) | 1 | 400 | 400 | E | PCNT count: [link](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h) |
| PCA9685 16-channel I2C PWM board (12 BTS7960 PWM lines; OE pin = hardware motor cut) | 1 | 250 | 250 | E | - |
| 12 V JGB37-545/GM37-545 gearmotor with Hall AB encoder, 1:50 (112 rpm no-load, 95 rpm / 4.8 kgf.cm rated); lower ratio (1:30-1:40) if the seller has a 12 V one; NOT the 1:90 | 6 | 1,500 | 9,000 | E | vendor 12 V table: [link](https://rcdrone.top/products/chihai-gm37-545abhl-dc-gear-motor-ab-hall-encoder) (spec only; no Indian price found) |
| Spare gearmotor | 1 | 1,500 | 1,500 | E | as motor line |
| BTS7960 motor driver module (43 A, IS current-sense pin), one per motor | 6 | 400 | 2,400 | E | range Rs 314-764: [link](https://robocraze.com/products/smartelex-bts7960-high-power-dual-channel-43a-dc-motor-driver-module) |
| MLX90640 32x24 thermal, 55 deg (7Semi breakout) | 1 | 4,585 | 4,585 | V | [link](https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible) (Probots Rs 4,799) |
| 5 MP OV5647 camera + Pi 5 22-pin FFC cable | 1 | 800 | 800 | E | - |
| VL53L5CX 8x8 multizone ToF (forward-down) | 1 | 760 | 760 | V | [link](https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor) |
| VL53L1X ToF (chute side + off side) | 2 | 400 | 800 | P | proposal line 8 (Rs 1,200 for 3) |
| BNO055 IMU | 1 | 1,800 | 1,800 | P | proposal line 7 |
| INA219 battery voltage/current monitor | 1 | 200 | 200 | V | range Rs 119-289: [link](https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html) |
| Magazine servo, chute hardware, break-beam pair | 1 | 800 | 800 | P | proposal line 9 |
| Magazine occupancy sensor + wiring | 1 | 200 | 200 | P | proposal line 10 |
| LiPo 3S 2200-3000 mAh 25C+ | 1 | 2,000 | 2,000 | E | - |
| LiPo balance charger | 1 | 800 | 800 | E | - |
| Distribution board, fuse, XT60, kill switch, wiring | 1 | 1,500 | 1,500 | P | proposal line 13 less the separate 5 A buck |
| Glass cloth, epoxy, PETG mandrels (R55 and R65 leg sets) | 1 | 1,500 | 1,500 | P | proposal line 14; cloth Rs 125-200/m2: [link](https://www.aajjo.com/product/fiber-glass-cloth-in-bengaluru-aarvi-industrial-materials) |
| Silicone (pod skins) + TPU 95A (toe pads, chute, bumper) | 1 | 1,600 | 1,600 | E | proposal had Rs 2,000 silicone+PU |
| PETG filament 1 kg | 1 | 1,200 | 1,200 | P | proposal line 16 |
| TPU 95A filament 0.5 kg (printed fallback C-legs and toe pads) | 1 | 900 | 900 | E | - |
| Aluminium/printed hubs, D-shaft couplers, fasteners | 1 | 1,300 | 1,300 | E | proposal had Rs 1,500 |
| Pod shell (Daruma capsule) + steel-shot ballast + 100 ml water pouch | 3 | 150 | 450 | E | - |
| Test arena: bricks, plywood step field, heat packs, colour dummies | 1 | 600 | 600 | E | - |
| Consumables and small spares | 1 | 1,500 | 1,500 | E | proposal had Rs 4,000 |


**Price-risk levers if quotes come in high [E].**

- Defer the second puck: −Rs 1,100.
- Swap MLX90640 for AMG8833 (Rs 2,005–3,421 [V-snippet, [zbotic](https://zbotic.in/product/amg8833-ir-88-thermal-imager-array-temperature-sensor-module/)]): saves about Rs 1,500–2,500 but halves the detection range. Not recommended.
- Use TB6612 + ACS712 instead of BTS7960 (Rs 209 per board and Rs 106–129 per sensor [V, notes B]): only valid if the chosen motor stalls at ≤ 3 A.
- If the motors cost more than the estimate, recover the difference with the Lite compute choices.

# 6. Ranked upgrade list

| # | Upgrade | Cost (Rs) | Scoring impact | Wow | Effort (wk) | Risk | ABR-II fit |
|---|---|---|---|---|---|---|---|
| 1 | 545-class encoder motors + rolling-tripod gait (replaces 520-class) | +1,200 vs the proposal's motor line | Enables every line (mobility is a prerequisite) | low | 1–2 | med | neutral |
| 2 | Bayesian-optimisation gait tuning on a rubble strip (20–40 trials) | 0 | Speed → protects the 20-pt bonus | high ("learns on hardware") | 1–2 | low | high (tunes compliant dynamics) |
| 3 | Daruma pod + steel-shot ballast + chute exit outside leg sweep | ~300 | Protects 30-pt deliveries and the innovation claim | med | 1–2 | low | high (soft, self-righting) |
| 4 | Time-aware scan-then-visit BT | 0 | +20 pt bonus margin | med | 2–3 | med | — |
| 5 | Classic ESP32 + Hall index (6 encoders in hardware) | −250 net | Gait reliability | low | 1 | low | — |
| 6 | VL53L5CX 2.5D grid + live map UI | 760 | Reliability (steps/holes), judge appeal | high | 2 | low | — |
| 7 | Leg force–deflection rig + graded ±45° ply schedule | 0 | Mobility | high for ABR-II | 1 | low | very high |
| 8 | Thermal + HSV fusion with persistence; optional <10k-param thermal CNN | 0 | Victim points, fewer wasted pods | med | 2–4 | med | — |
| 9 | Config-B pods: hail-and-listen + ESP-NOW reports | 2,200 (2 pucks) | 0 direct (dummies are inert) | very high | 3–4 | med | high |
| 10 | Pods as breadcrumb relays (multi-hop ESP-NOW) | 0 extra | 0 | high | 1–2 | med | — |
| 11 | Auto "rescue report" after the run (template; optional Gemma 3 270M) | 0 | 0 (judging) | high | 1 | low | — |
| 12 | TinyNav-style 8×8-ToF steering CNN in shadow mode | 0 | 0 (never in charge of a scored run) | high | 4–6 | high | — |
| 13 | LD19/D500 lidar SLAM map (Pro) | 7,550 | ~0 | high | 2–3 | med | — |
| 14 | Multi-pod TDOA zone localisation of taps (Pro) | 2,200+ | 0 | very high | 4–6 | high | — |
| 15 | HLK-LD2410C presence radar on one pod (Pro) | 585 | 0 (dummies do not breathe) | med | 1 | med | — |

**Not recommended [J, notes C/D]:**

- Hailo AI HAT+ (Rs 6,099+GST to 9,455).
- Stereo, OAK-D, Lepton (Rs 15–30k [E]).
- CO2 sensors (dummies emit none; SCD40 ≈ Rs 1,900, MH-Z19C Rs 2,431–3,539 [V-snippets]).
- VLMs, and RL-trained gaits. No compliant-RHex sim-to-real RL paper was found [V-absence].

# 7. Corrections to the current proposal

1. **BOM arithmetic.**
   - The 19 core lines sum to **Rs 45,750**, not 43,950. With the CO2 module the total is Rs 47,550.
   - Contingency is therefore **8.5%** (4.9% with CO2), not 12% (8%) [E, `bom.py`].
2. **Motor torque and stall current.**
   - "20 kg·cm" is not stated as rated or stall torque, and no speed is given. Indian tables list rated ≈ 28% of stall [V, notes B].
   - The 520-class JGB37 stalls at **0.8–1.2 A** and is too weak (3 kg·cm at 107 rpm).
   - 545/37D-class motors stall at around **5.5 A** (Pololu 37D [V, [Pololu](https://www.pololu.com/product/4757/faqs)]).
   - The 2.0 A assumption fits neither class. Size the drivers for at least 6 A per motor, then measure the actual stall current on the bench (current-limited supply).
3. **Drivers.**
   - A "dual 3 A continuous with current sense at Rs 500" part was not found.
   - The DRV8833 is out on 3S: VM is 10.8 V recommended and 11.8 V absolute maximum [V].
   - The L298N drops about 2 V [J, notes B].
4. **Encoders.**
   - The ESP32-S3 has **4** PCNT units, so six quadrature encoders cannot all decode in hardware [V, `soc_caps.h`].
   - Leg phase needs an absolute index. The risk table's "Hall index" appears nowhere in the BOM.
5. **The pod is bistable.**

   - v1 pod: cap rim at 41.8 deg tilt, cap depth 11.5 mm; tips over past 55.6 deg; CG height upright 32 mm, at barrier 36.4 mm, lying on side 30 mm -> side is the LOWER-energy rest: bistable, does NOT self-right from a side landing.
   - v2 pod Config B (70 mm capsule, 100 ml, 90 g steel shot, 20 g puck): base hemisphere R35, mass 250 g, CG 22.1 mm, CG/R = 0.63, righting margin R-CG = 12.9 mm -> self-rights (target CG/R <= 0.65)
   - v2 pod Config A (70 mm capsule, 100 ml, 100 g steel shot): base hemisphere R35, mass 240 g, CG 19.4 mm, CG/R = 0.55, righting margin R-CG = 15.6 mm -> self-rights (target CG/R <= 0.65)
   - v2 pod with only 30 g ballast (shows why ballast is needed): base hemisphere R35, mass 190 g, CG 27.8 mm, CG/R = 0.79, righting margin R-CG = 7.2 mm -> marginal: lower the CG

6. **The pod drop point overlaps the leg sweep.**
   - The pod centre is about 120 mm off the centreline and the outer leg face about 97 mm, so the pod's inner edge sits at about 90 mm [E, from proposal dimensions].
   - A C-leg can hit the pod as the robot walks off. Move the chute exit to ≥ 160 mm, or lower the pod base-first and pivot away.
7. **The time budget omits lane changes and turns:**

   - Proposal budget: 244 s. Adding the 3 x 1.0 m lane changes and 6 x 90 deg turns it omits: 292 s (margin to 300 s: 8 s, not 56 s).
   - v2 plan (15 s start scan, 3 lanes at 1.33 m, 3 approaches x 8 s, 3 deliveries x 15 s) at 0.12 m/s: 218 s
   - v2 plan (15 s start scan, 3 lanes at 1.33 m, 3 approaches x 8 s, 3 deliveries x 15 s) at 0.10 m/s: 243 s
   - v2 plan (15 s start scan, 3 lanes at 1.33 m, 3 approaches x 8 s, 3 deliveries x 15 s) at 0.08 m/s: 279 s

8. **Standoff inconsistency.** The approach halts at 150 ± 100 mm abeam (§13.2), but drop verification assumes a 400 mm standoff (§13.3).
9. **Prices.**
   - The MLX90640 55° is Rs 4,585–4,799 [V, [7Semi](https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible), [Probots](https://probots.co.in/mlx90640bab-thermal-image-camera-module-temperature-sensor-32x24-ir-infrared-array-fov-55-degrees.html)], not Rs 3,200.
   - The Pi 5 4 GB is Rs 7,800 before the SD card [V-snippet].
   - Missing lines: active cooler, 5 V 5 A buck, Pi 5 camera cable (22-pin), Hall sensors, fuse/XT60, battery monitor.
10. **The schedule is stale.** Gate 0 "in September" and the architecture decision in "early October" have both passed. See §8.
11. **Hip torque.** The proposal's static value is reasonable for level walking (B: a ±30° stance peaks at about 0.37 N·m). Torque has to be delivered *at the required speed*, which is what the 520-class fails. Climbing peaks are about 1.0–1.5 N·m [E, notes B and `checks.py`]:

    - mass 3.5 kg, leg R65: level-walk peak hip torque 0.74 N.m (7.6 kg.cm); climbing ~2x = 1.49 N.m (15.2 kg.cm)
    - mass 3.5 kg, leg R60: level-walk peak hip torque 0.69 N.m (7.0 kg.cm); climbing ~2x = 1.37 N.m (14.0 kg.cm)
    - mass 3.0 kg, leg R55: level-walk peak hip torque 0.54 N.m (5.5 kg.cm); climbing ~2x = 1.08 N.m (11.0 kg.cm)
    - C-leg R65: advance per revolution is the stride 2R sin(phi/2) = 65 / 92 / 113 mm for a 60 / 90 / 120 deg stance sweep (geometric maximum 2R = 130 mm). The earlier wheel formula pi*R*0.7 = 143 mm exceeded that maximum and under-stated the leg rpm needed (corrected 2026-11-29).
    - Leg rpm needed for 0.10 m/s with 30% slip: 132 rpm (60 deg sweep), 93 rpm (90 deg), 76 rpm (120 deg) as an average over the whole cycle; swing is the limit, see gait_motor.py.
    - JGB37-545 12 V table (vendor): 1:90 = 62 rpm no-load, 1:50 = 112 rpm no-load; with a 30% slip model the 1:90 reaches only about 0.04-0.05 m/s and the 1:50 about 0.07-0.09 m/s (gait_motor.py). The 1:90 is too slow.

12. **Rule assumptions are unverified.**
    - The 20/30/20 scoring, the 4 m arena, team-supplied packs and the victim count could not be confirmed publicly [V-absence, notes A].
    - If packs are organiser-supplied, the pod-as-pack idea needs a cradle that can also carry a standard pack.
    - If there are more than three victims, three pods cap aid points at 90.
13. **IMU wiring [J].** If the BNO055 is kept (Pro), put it on the ESP32 or use UART mode. Its I2C clock-stretching is a known source of trouble on the Raspberry Pi I2C bus.
14. **Power [E].** 545-class motors raise the walking current. Re-measure at Gate 0 before trusting the proposal's 50 W average and the 1.1 h endurance claim.

# 8. Timeline rebased from 2026-11-18

**The official PoC date was not found** [V-absence]. The proposal schedule ends around March 2027, and Plan A follows it. Secondary sources give an event window of 7 Oct 2026 to 28 Feb 2027 and a February 2027 finale [V-secondary, notes A], so **Plan B (fast track) assumes a PoC around mid-January** [E]. Ask the helpdesk, and commit to Plan B until they answer. Gate 0 keeps the mobility-first logic: nothing downstream starts until the mule has produced numbers.

| Window | Plan A (PoC ~early March 2027) | Plan B (PoC ~mid-January 2027) |
|---|---|---|
| 18–24 Nov | Helpdesk email (rules, dates). Order 2 candidate motors, 2 BTS7960, ESP32, VL53L5CX. Print mandrels R55/R65 and the pod prototype | Same, plus order the full v2 kit at once (accept the motor risk) |
| 25 Nov–8 Dec | **Gate 0a**: single-leg rig (stall torque via lever + luggage scale, current, temperature). Lay up leg sets. Pod side-drop test 20/20 | Gate 0a in 1 week, then build the mule |
| 9–22 Dec | **Gate 0**: mule on brick/rubble step field (speed, step height, tip rate, slip, current, temperature, recovery). Gait BO 20–40 trials. Decide R55/R65 and the motor; order the remaining motors | **Gate 0 + Gate 1** (integrated traversal, 5 runs) |
| 23 Dec–12 Jan | Integrated chassis; ESP32 firmware (phase lock, watchdog); thermal + HSV on bench; **Gate 1** | **Gates 2–4**: detection, approach, 30+ pod releases; video capture. **PoC submission** |
| 13–26 Jan | **Gate 2** detection (3 presets, false-positive log); **Gate 3** approach; map UI | (After the PoC) Config-B pods, paper pilot |
| 27 Jan–9 Feb | **Gate 4** (50 releases, 50 self-righting drops); **Gate 5** drop verification; pucks with hail-and-listen | Prototype stage per GUJCOST |
| 10–23 Feb | **Gate 6**: 10 timed full missions; fix the top 3 failure modes | — |
| 24 Feb–~5 Mar | PoC video and report; paper pilot data; buffer | — |

# 9. What will impress the judges

**Live demo (5 minutes) [J].**

1. **Scrutineering.**
   - Show the gauge-frame fit.
   - Load the cue preset from the arena's actual dummies (a colour swatch and thermal threshold captured on the spot).
2. **During the run.**
   - Show the live map on a laptop as **read-only telemetry**. Confirm the radio rules first; if they are strict, show the log only after the run.
   - The robot's panoramic scan lights up candidate icons on the map.
   - Each pod drop appears as a marker.
   - The pods blink, play a bilingual hail ("Can you hear me? If yes, tap three times." in Hindi and Gujarati) and report "alive" over ESP-NOW.
3. **After the run.**
   - Print or display a one-page **rescue report**: map, victims with confidence and evidence, pods with status, and a timeline.
   - Then show the log line that justified each decision.

**Evidence wall: the ABR-II proof [J].**

- Force–deflection plots for every leg (spring scale + ruler), with the graded ply schedule.
- A video of rigid versus compliant legs on the same stepfield.
- The v1 cylinder pod staying on its side next to the v2 Daruma pod righting itself. An honest failure-and-fix story is persuasive.
- The pod impact g-levels in a silicone shell versus a rigid PETG shell, measured with an IMU in the pod.

**3-minute PoC video plan.**

| Time | Content |
|---|---|
| 0:00 | "One pass is one sample": the problem |
| 0:20 | Rubble traverse, from robot height and overhead |
| 0:50 | Thermal + RGB overlay as victims are declared |
| 1:20 | Slow-motion pod drop and self-righting |
| 1:40 | A pod hails, a hidden tapper answers, the waveform shows the detection |
| 2:10 | Map and rescue report |
| 2:30 | Gate 0–6 tables using NIST-style test methods: stepfields ASTM E2828, pitch/roll ramps E2826, visual acuity E2566 [V, [ASTM E54.09](https://www.astm.org/jurisdiction-e5409)] |
| 2:50 | Cost slide: Rs 42,995 against Rs 50,000 |

# 10. Research-paper plan

**Working title:** *"Persistence beats a pass: robot-deployed aid pods as persistent acoustic sentinels for trapped-victim detection."*

**Novelty [J, notes E].**

- Already done:
  - Relay breadcrumbs: CERBERUS dropped about 4 WiFi nodes per carrier robot, chosen by a human [V-snippet, [arXiv 2207.04914](https://arxiv.org/pdf/2207.04914)].
  - Self-righting sensor nodes [V, [US10254114B2](https://patents.google.com/patent/US10254114B2/en)].
  - Ejected disaster sensor nodes [V, [US10680662B2](https://patents.google.com/patent/US10680662B2/en)].
  - Seismic/acoustic life detectors.
- Not found: a robot-placed **aid pack that actively hails and listens**, or a measured persistence model.
- Coverage was limited (about 17 searches). Do an Espacenet / InPASS search before claiming "first". The Indian site needs a CAPTCHA and was not searched [V, notes E].

**Hypotheses.**

- **H1.** A pod dwelling for 10 min detects an intermittent simulated victim with P ≥ 0.9, against ≤ 0.2 for a 2 s robot pass. The result should match P = 1 − exp(−λ·p_d·T) within 0.1.
- **H2.** Hailing every 30 s raises detection by ≥ 0.15 absolute compared with listening only.

**Setup.**

- A 1.2 × 1.2 m rubble box with a void.
- A speaker or solenoid tapper under 10, 30 or 50 cm of cover, firing on a Poisson schedule (λ = 1/20 and 1/60 s⁻¹, seed logged).
- Robot-only baseline: the same detector code on a robot microphone passing in 2 s, plus a 10 s stop-and-listen.
- About 180 pod trials. Three pods run in parallel, so this is roughly 30 h of unattended logging.
- **Cost:** about Rs 1,500 for the test bed plus the pucks already in the BOM [E].

**Metrics and statistics.**

- Time-to-first-detection (Kaplan–Meier curves, log-rank test).
- P(detect by T) with Clopper–Pearson 95% CIs.
- Maximum-likelihood fit of λ_eff, with a Kolmogorov–Smirnov goodness-of-fit test.
- Fisher/McNemar test for hail versus listen-only.
- False alarms per hour (with noise playback), ESP-NOW delivery ratio, and mAh per hour.
- **The real scientific content is measuring p_d as a function of depth** [J].

**Venues [V/E, notes E].**

| Venue | Status | Fit |
|---|---|---|
| **IEEE SSRR 2027** (primary) | No call yet; SSRR 2026 had a 19 June deadline [V-snippet], so expect about June 2027 [E] | Best topical fit |
| **IEEE GHTC 2027** | Dates TBD; the 2026 deadline was mid-May [V-snippet] | Humanitarian framing |
| ICRA 2027 workshops | Workshop papers usually due about March–April 2027 [E]; the main deadline has passed [V, [ICRA 2027](https://2027.ieee-icra.org/announcements/call-for-technical-papers/)] | Workshop paper |
| IROS 2027 workshops | Main deadline listed as 1 Mar 2027 [V-snippet] | Workshop paper |

**Posting order.** Post an arXiv preprint after the PoC. A second, smaller paper (compliant-leg characterisation + BO gait on rubble) is possible but less novel.

# 11. Sources

Every source cited above is linked inline. The full deduplicated list, grouped by workstream, is in **`sources.md`** (generated from `notes/*.md` and this report). The most decision-critical primary sources are:

- [ESP-IDF soc_caps (ESP32-S3)](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32s3/include/soc/soc_caps.h) and [ESP-IDF soc_caps (ESP32)](https://raw.githubusercontent.com/espressif/esp-idf/v5.0/components/soc/esp32/include/soc/soc_caps.h)
- [Probots JGB37-520 107 rpm table](https://probots.co.in/jgb37-520-dc12v-107-rpm-miniature-speed-reduction-gear-dc-motor.html) and [JGB37-545B 66 rpm encoder listing](https://leeselectronic.com/en/product/41519-gear-motor-jgb37-545b-66rpm-w-encoder.html)
- [TI DRV8833 datasheet](https://www.ti.com/document-viewer/DRV8833/datasheet/detailed_description)
- [RHex-style fibreglass leg design study (PMC4808748)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4808748)
- [VL53L5CX datasheet](https://cdn.sparkfun.com/assets/6/e/3/0/6/vl53l5cx-datasheet.pdf)
- [Hexapod lidar bounce study (PMC10820142)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10820142/)
- [TinyNav arXiv 2603.11071](https://arxiv.org/abs/2603.11071); [Learning to Seek arXiv 1909.11236](https://arxiv.org/abs/1909.11236v6); [Thermal CNN on MCU arXiv 2212.08415](https://arxiv.org/pdf/2212.08415)
- [Robofest portal: Stages](https://robofest.gujarat.gov.in/Robofest/Stages), [Prize details](https://robofest.gujarat.gov.in/Robofest/PrizeDetails), [Eligibility](https://robofest.gujarat.gov.in/Robofest/Eligibility)
- [CERBERUS SubT (arXiv 2207.04914)](https://arxiv.org/pdf/2207.04914); [US10254114B2](https://patents.google.com/patent/US10254114B2/en); [US10680662B2](https://patents.google.com/patent/US10680662B2/en)

**Known gaps, stated plainly.**

- The official ABR track rules were not found.
- No Indian price was found for 545-class encoder motors; the motor line is an estimate.
- There are no Pi 5 benchmarks for depth networks or SLAM.
- No VLM latency figures were found for the Pi 5.
- No measured speeds were found for hobby RHex builds.
- Several prices come from search snippets, not checkout pages.
