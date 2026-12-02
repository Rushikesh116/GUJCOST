# D - Tiny-AI autonomy (SHRAVAN)
Labels: [V] verified with URL, [E] estimate, [J] judgement.

## 1. MCU-scale navigation policies
- **TinyNav** [V] arXiv 2603.11071, "TinyNav: End-to-End TinyML for Real-Time Autonomous Navigation on Microcontrollers" (Pooria Roy + 4 authors, cs.RO, Mar 2026, CUCAI 2026). Custom-trained quantised 2D CNN, ~23k params, input = sliding window of 20 depth frames, output = steering + throttle, ~30 ms inference. https://arxiv.org/abs/2603.11071
  - Caveats [V]: abstract gives NO success rate or failure cases (only Grad-CAM/correlation "consistent obstacle avoidance"); learning paradigm not stated in abstract (repo/search summary implies supervised imitation [E]). Hardware per search summary is a Waveshare ESP32-P4 board + Sipeed MaixSense A010 ToF (100x100 @ up to 20 FPS), NOT an ESP32-S3. The ESP32-P4 is faster than the S3 (Espressif's person-detection: P4 73 ms vs S3 54 ms in that table, so not strictly faster in that benchmark - treat P4 vs S3 as unresolved). Code: github.com/regularpooria/tinynav (repo claim of 30 ms is not independently measured). https://arxiv.org/html/2603.11071v1
  - [J] Useful as a pattern, not as evidence of robustness: single workshop-level paper, no quantitative success metrics found.
- **Learning to Seek** [V] Duisterhof et al., arXiv 1909.11236: deep-RL policy on Crazyflie Cortex-M4, fits in 3 kB at 8-bit, inputs = 4 laser ranges + 2 light features, 94% success in cluttered randomised sim/field tests (vs 80% prior), up to 70% more efficient than a finite-state-machine baseline (figures vary across versions). Trained in simulation, run on-board. https://arxiv.org/abs/1909.11236v6
  - [J] Lesson: tiny input (4 ranges), tiny policy, sim training works - for navigation with 4-8 range readings. A hand-written FSM is the baseline to beat.
- **PULP-Dronet / Tiny-PULP-Dronet** [V existence] camera CNN predicting collision probability + steering angle on 27-g nano-drone (GAP8). Tiny-PULP-Dronets arXiv 2407.02405; distillation work 2407.12675. A poster reports ~8 FPS with ~82% collisions detected for a related system [V poster, indicative only]. Exact params/latency for Tiny version: not extracted. https://arxiv.org/pdf/2407.02405v1.pdf
- Other VL53L5CX learned avoidance on MCU: not searched in depth (budget) - "not found".

## 2. ESP32-S3 toolchains
- [V] Espressif esp-tflite-micro readme, person_detection invoke(): ESP32-S3 2300 ms without ESP-NN, **54 ms with ESP-NN** @240 MHz; ESP32 380 ms; ESP32-C3 426 ms; ESP32-P4 73 ms. https://components.espressif.com/components/espressif/esp-tflite-micro
- Third-party blog claims ~200 ms for a MobileNetV1 96x96 on S3, no setup given - low reliability [V as claim].

## 3. Thermal (MLX90640)
- [V] Vandersteegen et al. arXiv 2212.08415 "Person Detection Using an Ultra Low-resolution Thermal Imager on a Low-cost MCU": CNN + background subtraction, <10k params, up to 91.62% F1, 87 ms STM32F407 / 46 ms STM32F746; own dataset 190 clips ~96k frames, ceiling-mounted views; 15.6% F1 above Melexis software. https://arxiv.org/pdf/2212.08415
- [V claim] Hot-pixel count (>=70 hot pixels) used for human following on a Cortex-M4 without NN.
- [J] Ceiling-mount data != low-angle robot view; dummies for the arena may be heater packs, where a threshold/blob detector beats a CNN.

## 4. Sound (ESP-SR)
- [V] MultiNet (command recognition) is listed for ESP32-S3 (and P4/S31), not ESP32-C3; WakeNet9s/10s are the options for chips without SIMD/PSRAM, e.g. ESP32-C3. https://raw.githubusercontent.com/espressif/esp-sr/HEAD/README.md
- [J] Pods with C3: use wake-word-light or plain energy/spectral tap detection or Edge Impulse; "help" keyword on C3 not verified.
- [V] ESP-DL on S3: YOLO11n 640x640 ~26,000 ms, 320x320 ~7,698 ms (mAP50-95 0.370 / 0.276) - i.e. object detectors are NOT real-time on S3 (https://developer.espressif.com/workshops/edge-ai-with-esp32-s3/assignment-6/). Face recognition 287 ms int8 (https://docs.espressif.com/projects/esp-dl/en/latest/esp32/performance.html). No MobileNet figure found; mobilenetv2_cls example exists.
- [J] Rule of thumb from these numbers: S3 handles ~10-50k-param int8 CNNs on small inputs in tens of ms; anything camera-detector sized goes to the Pi.

## 4b. Edge Impulse audio
- [V] No ESP32-S3 KWS latency found. Edge Impulse paper (https://arxiv.org/pdf/2212.03332): on Arduino Nano 33 BLE, MFCC DSP 579-770 ms, inference 197-437 ms, 73-75% accuracy in those configs; DSP can equal/exceed inference time. Not transferable to S3 [J].
- [E] For a pod, a knock/tap detector (band energy + onset thresholds) or a ~10k-param 1D-CNN on log-mel is realistic; "help" keyword in a noisy arena is a risk - treat sound as a cue, not a gate.

## 5. Learned gaits / RL for hexapods; Buehler clock tuning
- [V] No RL paper on RHex with compliant legs and sim-to-real found. Related: blind hexapod RL with adversarial motion priors, zero-shot to real (https://arxiv.org/pdf/2511.03167); PPO in Isaac Gym with torque controller (https://www.mdpi.com/2076-0825/15/1/33); Berkeley hexapod sim-to-real thesis (https://www2.eecs.berkeley.edu/Pubs/TechRpts/2022/EECS-2022-146.html); RHex-oriented CPG vs learned controller discussion 2026 (https://arxiv.org/pdf/2603.09147); sim friction sim2real note: same reward gave "pronk" gait (https://arxiv.org/pdf/2503.01255).
- [V] RHex Buehler-clock tuning precedent: Nelder-Mead + visual servoing (https://core.ac.uk/download/76389351.pdf); terrain-adaptive overlay on 2 Buehler parameters + speed setpoint (https://www.colorado.edu/center/spacegrant/media/1254); RHex morphology+control co-design, 100 sim trials then hardware (https://arxiv.org/pdf/2405.05096v1.pdf).
- [V] On-hardware Bayesian-style optimisation: Cully et al. 2015 hexapod, 36 params, working controller in ~12-15 trials (as summarised in https://arxiv.org/pdf/1805.02732); Daisy hexapod <10 trials (https://arxiv.org/pdf/1907.04796). No paper applying BO directly to Buehler-clock params on a real RHex was found.
- [J] RL for SHRAVAN in 3 months by students: not realistic nor needed. Compliant-leg contact is hard to simulate, the robot is clock-driven by design, and the gait only has ~4-5 knobs (period, duty cycle, swing-phase width, phase offset, leg sweep angle - [E]). Recommended: 20-40 on-robot trials on a rubble test strip using BO (e.g. scikit-optimize/BoTorch) with objective = distance in 10 s minus IMU roll/pitch variance; or a grid + Nelder-Mead. Cost ~0 Rs, one weekend.

## 6. Small LLMs/VLMs on Pi 5 (measured, secondary sources - none from llama.cpp's own repo)
| Model | Tokens/s (decode) | Engine | Source |
|---|---|---|---|
| Gemma 3 270M | ~22 (prefill ~45), ~400 MB RAM | Ollama, Pi5 8GB | https://www.kunalganglani.com/blog/gemma-3-raspberry-pi-5-benchmark.md [V as claim, approximate] |
| Gemma 3 1B | ~10-11.5 (prefill ~25) | Ollama | same + https://stratospherelinuxips.readthedocs.io/en/develop/immune/research_rpi_llm_performance.html (11.53) |
| Qwen2.5 1.5B Q4_K_M | 9.97 | Ollama | stratosphere page [V] |
| Qwen2.5 3B | 5.2 | Ollama | same |
| SmolLM2 1.7B Q4_K_M | 8.23 | Ollama | same |
| Qwen2.5 0.5B | ~8 (one review, dubious - lower than 1.5B) | Ollama | not trusted [J] |
- llama.cpp is reported 10-20% faster than Ollama (stratosphere page). Qwen2.5-0.5B, SmolLM2-360M, TinyLlama measured numbers: not found in a trustworthy form. Pi 5 memory bandwidth ~11.8 GB/s, decode ~ bandwidth / bytes per token (Arm learning path https://learn.arm.com/learning-paths/cross-platform/llm-decode-roofline/threads-and-size/). Pi 5 throttles at 85 C, ~7-8 W full load, needs active cooler.
- VLMs: SmolVLM-256M/500M and Moondream2 Pi 5 image-to-answer latency: NOT found. [E] expect multiple seconds to tens of seconds per image on Pi 5 CPU; must be benchmarked by the team with llama-mtmd-cli.
- Prefill matters: a 300-token prompt at 25-45 tok/s is 7-12 s before the first word [E from V rates].
- **Verdict [J]:** No LLM/VLM in the 5-minute control loop: latency of seconds, uses CPU and RAM the perception stack needs, power/thermal draw, nondeterministic output, and a hallucinated command in a scored run is worse than none. Acceptable roles OFF the critical path: (a) post-run operator report written from a structured JSON log (templated text works as well - do the template first), (b) demo/judge-facing narration, (c) at most a pre-run mission-config parser. Rules-based BT replans (e.g. "victim unreachable -> skip") need no language model.

## 7. Architecture and cheap autonomy
- [V] Behavior trees vs FSMs: BTs more modular/reactive as complexity grows (https://arxiv.org/pdf/2208.04211, https://arxiv.org/pdf/2010.06256); py_trees (Python) vs BehaviorTree.CPP (C++, used by Nav2). Pi resource use for either: not found; [E] a ~30-node tree ticking at 10-20 Hz in py_trees is negligible on a Pi 5.
- [V] RoboCup Junior Rescue examples: Maze team used Pi for BFS mapping + Arduino over serial, camera for letter/colour victims and thermal IR for heat victims (https://rescue-community-website.pages.dev/events/2020/virtual/video/junior48); a 2025 Rescue Line team used Pi 5 (logic/AI) + Pico (real-time) + Coral USB + two YOLOv8 models (https://github.blesdmm.dns-dynamic.net/JamesBond6873/Airborne_Rescue_Line_2025 - URL as returned by search, verify). Australian organisers note a simpler, more reliable robot often beats an advanced one (https://www.robocupjunior.org.au/rescue-maze/).
- [V] Frontier exploration = BFS on occupancy grid to nearest frontier; boustrophedon = sweep pattern; grid-based variants are cheap (https://arxiv.org/pdf/1806.03581). No head-to-head compute benchmark found.
- [J] Layering: L0 reflex on ESP32-S3 (gait clock, watchdog, IMU tip-over recovery, ToF stop - ms); L1 tactical on Pi (BT at 10 Hz: steer by ToF/heading, thermal blob -> approach, pod drop); L2 strategic: pre-planned lawn-mower over ~4 m arena with dead-reckoning/IMU yaw (RHex odometry is poor at 0.10 m/s on rubble, so re-localise on arena walls with ToF). At 0.10 m/s, 5 min = max ~30 m of travel [E: 0.1x300] so a 4 m arena sweep with 0.5 m lane spacing is ~8 lanes x 4 m = 32 m: coverage is TIME-BOUND, prioritising likely victim zones beats full coverage. This is the key planning insight, [J].

## 8. Data plan (no verified sources fetched; [E]/[J])
- Thermal: record MLX90640 frames (raw 768 floats) from the real robot's height with dummies/heat packs at 0.3-2 m and distractors (sunlight, lamps, motor heat); label by CVAT/Label Studio/Roboflow bounding boxes or simply a centroid; 2-5k frames suffice for a <10k-param net [E]. Baseline first: threshold + connected components.
- Colour victims: HSV thresholding first; train a small YOLO/mobilenet-SSD on Pi only if lighting breaks thresholds (200-500 images [E]). Synthetic data/sim: little value for 32x24 thermal; modest value for colour (render augment backgrounds) [J].
- Navigation net (TinyNav-style): imitation data = ToF 8x8 frames + operator steering; hundreds of minutes would be needed [E]; a hand-tuned potential-field/vector-histogram on the 8x8 grid is the baseline.

## Table: where tiny models help vs classical control
| Function | Model type | Params | In -> Out | Runs on | Latency | Power | Training data | Verdict |
|---|---|---|---|---|---|---|---|---|
| Gait generation | Buehler clock (no NN) | ~5 knobs | clock phase -> motor targets | ESP32-S3 | <1 ms | negligible | 20-40 BO trials on robot | Classical; tune by BO. RL not worth it [J] |
| Obstacle avoid (ToF 8x8 / 4 ranges) | rule/potential field; optional TinyNav-style CNN | 0 vs ~23k [V TinyNav] | ToF grid -> steer | ESP32-S3 or Pi | <1 ms vs ~30 ms (P4 claim) | mW | none vs imitation logs | Classical first; CNN only as stretch, no robustness evidence [V] |
| Heat victim detect | threshold+blob, optional tiny CNN | 0 vs <10k [V 2212.08415] | 32x24 -> detect/bearing | Pi or S3 | <5 ms vs 46-87 ms (STM32) | mW | 2-5k own frames | Threshold first; CNN if false alarms [J] |
| Colour victim detect | HSV; small CNN/YOLO if needed | 0 / ~1-3M [E] | RGB -> bbox | Pi 5 | ms / ~50-200 ms [E] | 3-7 W Pi | 200-500 imgs | Classical first |
| Pod sound (tap/voice) | energy/onset or tiny 1D-CNN | 0 / ~10k [E] | mic -> event | ESP32-C3 pod | ~10-100 ms [E] | mW | 1-2 h recordings | Hybrid; unverified on C3 |
| Voice keyword on robot | ESP-SR MultiNet | n/a | audio -> command | ESP32-S3 (not C3) [V] | not found | - | pretrained | optional |
| Mission logic | behaviour tree | 0 | state -> action | Pi | ms | - | none | Classical, required |
| Coverage/exploration | lawn-mower + frontier | 0 | grid -> waypoint | Pi | ms | - | none | Classical |
| Operator report / hail text | LLM 270M-1.5B | 270M-1.5B | JSON -> text | Pi 5 | ~22-10 tok/s [V approx] | +~3-4 W [E] | none | Off-loop only; template first |
| Image Q&A (VLM) | SmolVLM etc. | 256M-500M | image -> text | Pi 5 | not found (seconds+ [E]) | - | none | Nowhere |

## Honest answer
Yes, a ~23k-param CNN can steer on an ESP32-class chip (TinyNav claim), and a 3 kB RL policy can seek a source (Learning to Seek). But the evidence is thin (TinyNav reports no success rates; both are on wheeled/flying platforms) and the cheapest, most reliable path for Robofest is classical: Buehler clock + ToF reflexes + behaviour tree + thresholded thermal/colour detectors, with one small learned model (thermal CNN or TinyNav-style) as an optional, measured upgrade.

## Open questions
- TinyNav hardware (P4 vs S3) and whether a trained model transfers to a 0.1 m/s legged robot with camera shake: unknown.
- VL53L5CX learned avoidance on MCU: not searched in depth.
- Measured Pi 5 llama.cpp numbers for Qwen2.5-0.5B, SmolLM2-360M and any VLM: not found; benchmark on team's Pi.
- ESP32-C3 audio keyword accuracy: not found.

## Sources
- https://arxiv.org/abs/2603.11071 ; https://arxiv.org/html/2603.11071v1
- https://arxiv.org/abs/1909.11236v6
- https://arxiv.org/pdf/2407.02405v1.pdf ; https://arxiv.org/pdf/2407.12675.pdf
- https://components.espressif.com/components/espressif/esp-tflite-micro
- https://developer.espressif.com/workshops/edge-ai-with-esp32-s3/assignment-6/ ; https://docs.espressif.com/projects/esp-dl/en/latest/esp32/performance.html
- https://arxiv.org/pdf/2212.08415 ; https://arxiv.org/pdf/2212.03332
- https://raw.githubusercontent.com/espressif/esp-sr/HEAD/README.md
- https://arxiv.org/pdf/2511.03167 ; https://arxiv.org/pdf/2603.09147 ; https://arxiv.org/pdf/2503.01255 ; https://www2.eecs.berkeley.edu/Pubs/TechRpts/2022/EECS-2022-146.html
- https://core.ac.uk/download/76389351.pdf ; https://www.colorado.edu/center/spacegrant/media/1254 ; https://arxiv.org/pdf/2405.05096v1.pdf ; https://arxiv.org/pdf/1805.02732 ; https://arxiv.org/pdf/1907.04796
- https://stratospherelinuxips.readthedocs.io/en/develop/immune/research_rpi_llm_performance.html ; https://www.kunalganglani.com/blog/gemma-3-raspberry-pi-5-benchmark.md ; https://learn.arm.com/learning-paths/cross-platform/llm-decode-roofline/threads-and-size/
- https://arxiv.org/pdf/2208.04211 ; https://arxiv.org/pdf/2010.06256 ; https://arxiv.org/pdf/1806.03581
- https://rescue-community-website.pages.dev/events/2020/virtual/video/junior48 ; https://www.robocupjunior.org.au/rescue-maze/
