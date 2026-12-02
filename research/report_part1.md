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

