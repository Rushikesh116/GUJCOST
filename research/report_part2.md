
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

<!--BOM_TABLES-->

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

<!--CHECKS_POD-->

6. **The pod drop point overlaps the leg sweep.**
   - The pod centre is about 120 mm off the centreline and the outer leg face about 97 mm, so the pod's inner edge sits at about 90 mm [E, from proposal dimensions].
   - A C-leg can hit the pod as the robot walks off. Move the chute exit to ≥ 160 mm, or lower the pod base-first and pivot away.
7. **The time budget omits lane changes and turns:**

<!--CHECKS_TIME-->

8. **Standoff inconsistency.** The approach halts at 150 ± 100 mm abeam (§13.2), but drop verification assumes a 400 mm standoff (§13.3).
9. **Prices.**
   - The MLX90640 55° is Rs 4,585–4,799 [V, [7Semi](https://vishaworld.com/products/7semi-mlx90640-55-fov-thermal-camera-ir-array-breakout-qwiic-compatible), [Probots](https://probots.co.in/mlx90640bab-thermal-image-camera-module-temperature-sensor-32x24-ir-infrared-array-fov-55-degrees.html)], not Rs 3,200.
   - The Pi 5 4 GB is Rs 7,800 before the SD card [V-snippet].
   - Missing lines: active cooler, 5 V 5 A buck, Pi 5 camera cable (22-pin), Hall sensors, fuse/XT60, battery monitor.
10. **The schedule is stale.** Gate 0 "in September" and the architecture decision in "early October" have both passed. See §8.
11. **Hip torque.** The proposal's static value is reasonable for level walking (B: a ±30° stance peaks at about 0.37 N·m). Torque has to be delivered *at the required speed*, which is what the 520-class fails. Climbing peaks are about 1.0–1.5 N·m [E, notes B and `checks.py`]:

<!--CHECKS_TORQUE-->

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
