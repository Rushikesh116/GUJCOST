# Workstream C: perception, cheapest 3D mapping, victim sensing

Checked 2026-11-18. Labels: [V] verified from a fetched/search-result page, [E] estimate, [J] judgement. Budget used: 17 searches, 2 fetches (one 403, one timeout). Many Indian prices come from search-result snippets, not full product-page fetches, so treat them as "snippet-verified"; confirm at checkout. Indian prices fluctuate by 2x between vendors.

## 1. Verdict first

[J] Full 3D mapping is not needed to score. Points come from (a) finding victims (20 each), (b) delivering packs (30 each), (c) a time bonus. All three need: victim detection, local obstacle avoidance, and enough pose estimate to return to a victim location in a ~4 m arena. A 2D occupancy/coverage grid plus reactive multizone ToF is sufficient for the arena. The cheapest "impressive for judges" map is a 2.5D height/occupancy grid built from one VL53L5CX (or the existing VL53L1X trio) plus IMU pitch, with victims pinned on it as thermal/RGB icons. A real 3D point cloud is a demo luxury.

[J] Biggest practical risk is not sensor cost but the RHex gait: body bounce corrupts any scan. A study on a micro-hexapod with a 2D lidar (RPLIDAR A1M8) found gait-induced body-axis changes fluctuate the point cloud and reduce map accuracy, and suggests IMU compensation [V] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10820142/ . Mitigation [E]: sample ranges only at the stance/neutral phase (gate on BNO055 pitch/roll under ~2 deg), or tilt-compensate each zone with IMU quaternion.

## 2. Ranked "cheapest 3D / depth" table (cost vs useful capability on SHRAVAN)

| Rank | Option | INR (checked 2026-11-18) | Specs | What it does on this robot |
|---|---|---|---|---|
| 1 | Existing 3x VL53L1X + IMU, gait-gated | already owned (module ~Rs 500-900 each [E]) | single zone, ~4 m | Reactive avoidance and a 2D grid by yaw sweep; zero added cost. 2.5D only by pitch nod |
| 2 | VL53L5CX 8x8 ToF (SmartElex) | Rs 760 incl GST Robocraze https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor ; Rs 1,324 robu.in https://robu.in/ (SKU R101042, per search snippet; direct fetch 403) | 8x8 or 4x4 zones, 2-400 cm, up to 60 Hz, diag FoV ~63 deg (sources disagree 61-65) [V] https://cdn.sparkfun.com/assets/6/e/3/0/6/vl53l5cx-datasheet.pdf | Best value: 64-pixel depth image, ramp/step/wall-edge detection, 2.5D local height grid. 8x8 rate is lower than 60 Hz [E ~15 Hz at 8x8 per datasheet test conditions] |
| 3 | TF-Luna single-point (nodding) | Rs 1,795+GST probots (out of stock) https://probots.co.in/benewake-tf-luna-lidar-distance-sensor-8m-uart.html ; Rs 3,599 thinkrobotics | 0.2-8 m, ~100 Hz [E] | Poor value vs VL53L5CX; skip |
| 4 | LD19 / D500-class 2D lidar (LD06 not found in India) | Rs 7,541 rees52 (sold out), Rs 7,831 nanocomponent, Rs 9,628 robotools https://robotools.in/shop/sensor/lidar-sensor/ldrobot-dtof-ld19-laser-ranging-sensor-360-omni-directional-lidar-uart-bus-with-12m-range ; D500 kit Rs 7,999 robu / Rs 7,549.99 thinkrobotics | 360 deg, 12 m, 10 Hz, 4500 pts/s [V snippet] | Gives a real SLAM map (Hector/slam_toolbox). 15-19% of budget. Works on 4 m arena but body bounce + 10 Hz hurts; rubble blocks plane |
| 5 | RPLIDAR C1 | Rs 9,349-9,999 thinkrobotics https://thinkrobotics.com/collections/lidars-online ; Rs 6,681 for C1M1-R2 kit zbotic https://zbotic.in/product/slamtec-rplidar-c1m1-r2-portable-tof-laser-scanner-kit-12m-range/ | 360 deg, 12 m, dToF, IP54 [V snippet] | Better quality than LD19, higher cost; only if judges' "SLAM map" is a goal |
| 6 | Pi 5 stereo (2 CSI cams) | 2nd camera ~Rs 1,500-3,000 [E]; Pi 5 has 2 CSI ports | StereoSGBM Pi 5 fps: not found | CPU-heavy, needs calibration, bounce blurs rolling-shutter. Not recommended |
| 7 | Arducam ToF (240x180, 30 fps Pi4, 2 m near/4 m far) | not listed in India; ~USD 50-72 abroad (~Rs 4,500-6,500 + duty) [V] https://thepihut.com/products/time-of-flight-camera-for-raspberry-pi | 940 nm VCSEL, MIPI, Pi 5 needs firmware update [V] | Real depth image; sunlight/IR ambient in an outdoor/lit venue degrades ToF [E]; import risk |
| 8 | Monocular depth (Depth Anything V2 S / MiDaS) | AI HAT+ 13 TOPS: US$70; India Rs 6,099+18% GST electropi (out of stock), Rs 9,455 moglix https://www.electropi.in/official-raspberry-pi-ai-hat-13-tops | Pi 5 CPU/Hailo-8L fps for Depth Anything V2 S: not found. Seeed ships a Hailo-8 ViT-S at 224x224, no fps [V] | Relative (not metric) depth; expensive for what it gives; skip |
| 9 | OAK-D Lite / Kinect v1 | not searched (budget) | - | OAK-D Lite ~USD 150 [E, unverified]; Kinect v1 needs Pi USB + 12 V and is heavy; skip |

[J] Ranking by cost-vs-capability: 1 (free) > 2 (Rs 760-1,324) >> 4/5 (lidar, Rs 7-10k) > 7 > 8. Cheapest 3D answer to the user's question: add one VL53L5CX (under Rs 1,400) and fuse with IMU to make a 2.5D grid.

## 3. SLAM / mapping software on a Pi

Measured numbers specific to a Pi 5 were not found. What I found:
- Hector SLAM much lighter than Cartographer: roughly 15% vs 80% CPU, but in Gazebo simulation, not a Pi [V] https://pmc.ncbi.nlm.nih.gov/articles/PMC9506160/table/sensors-22-06903-t013
- slam_toolbox ~70% CPU vs Cartographer ~80% in a 2025 simulated comparison, hardware unstated [V] https://www.mdpi.com/2079-9292/14/24/4822
- A blog claims full SLAM+Nav2 on a Pi 4 is 70-90% CPU (not a benchmark) [V snippet] https://zbotic.in/?p=597841
- Not benchmarked here (no source found): RTAB-Map, ORB-SLAM3, KISS-ICP, OpenVINS/VINS-Mono on Pi 5. [E] Visual-inertial SLAM is risky with bounce blur and a 4 m featureless arena; skip.
- Hexapod papers use hector_slam on a six-legged SAR robot [V snippet, see PMC10820142 neighbours]. VILENS fuses visual/inertial/lidar/leg odometry with an online velocity-bias term to handle slip [V] https://arxiv.org/pdf/2107.07243 .

Leg odometry on RHex: 0.10 m/s commanded speed will not equal actual speed on rubble; slip is uncontrolled. [E] Expect 10-30% distance error per run without correction; no measured RHex number found. [J] Use: gait-phase dead-reckoning for distance, BNO055 for heading, correct with ToF wall distances (the arena has walls: a 4 m box makes ToF wall-snapping an easy loop-closure substitute).

Representations [J]: 2D occupancy grid (numpy, 5 cm cells, 80x80) is trivial on the ESP32/Pi. 2.5D elevation grid adds a height value per cell from VL53L5CX rows. OctoMap is overkill for this arena.

Judge-impressive cheapest recipe [J]: Pi 5 runs a Python occupancy+height grid with victim markers and the robot's path, streamed over web UI. Hardware add: VL53L5CX only (~Rs 1,000). If the team wants a "real SLAM" demo, add LD19 (~Rs 7,500-8,000) and run Hector SLAM on a stationary-scan basis (scan only during stance).

## 4. Victim sensing table

| Sensor | INR (2026-11-18) | Specs / fps | Fit |
|---|---|---|---|
| MLX90640 55 deg | not fetched; same vendor family as below | 32x24, up to 64 Hz (I2C) [E from datasheet knowledge, not re-verified] | Already owned; keep |
| MLX90640 110 deg | Rs 6,500 thinkrobotics https://thinkrobotics.com/collections/thermal-cameras-online ; Rs 6,434 zbotic https://zbotic.in/product/waveshare-mlx90640-ir-array-thermal-imaging-camera-32x24-pixels-110-fov/ ; Rs 11,599 electronicscomp ; 7Semi Rs 3,995 + GST https://vishaworld.com/products/7semi-mlx90640-ir-thermal-camera-breakout-110-fov-i2c [V snippets] | 110 deg FoV, same pixels so fewer pixels per victim | Wider coverage helps search; but a dummy at 1-2 m is ~few pixels either way. Not worth Rs 4-6k |
| MLX90641 | Rs 6,299 thinkrobotics https://thinkrobotics.com/es/products/mlx90641-ir-array-thermal-imaging-camera-55-fov-i2c-online ; Rs 8,049 robu (Seeed Grove, price history) | 16x12 | Worse than 90640, similar price; skip |
| AMG8833 | Rs 2,005-3,421 zbotic https://zbotic.in/product/amg8833-ir-88-thermal-imager-array-temperature-sensor-module/ ; robu SKU 456119 (price not in snippet) | 8x8, 10 fps [E] | Cheap backup/pod sensor, too coarse for localisation |
| Heimann HTPA32x32 | not found | - | Not sourced in India; skip |
| FLIR Lepton 3.5 | Rs 15,000-30,000 [E, one guide only] https://zbotic.in/thermal-camera-module-fever-detection-and-electronics-debugging/ | 160x120 [E] | Over budget |
| HLK-LD2410C | Rs 495+GST probots (out of stock) https://probots.co.in/hlk-ld2410c-24ghz-mmwave-human-presence-sensor-bluetooth.html | 24 GHz presence, ~6 m [V snippet] | Pod-mounted presence/micro-motion; unreliable while robot moves |
| HLK-LD2450 | Rs 999 incl probots https://probots.co.in/hlk-ld2450-24ghz-mmwave-tracking-radar-sensor.html | up to 3 targets, X/Y/speed [V] | Moving people only; dummies are static, so no use |
| Seeed MR60BHA2 | ~Rs 4,990 + shipping (XIAO C6 bundle, Fruugo) [V snippet, single listing] | 60 GHz breathing/heart rate | Dummies do not breathe; useless for the likely scoring; show-off only |
| Infineon BGT60TR13C, TI IWR6843, MR24HPC1 | not searched/found | - | Over budget or out of scope [J] |
| INMP441 / ICS-43434 / SPH0645 | not priced (budget) | I2S MEMS | INMP441 is typically Rs 250-500 [E] |
| SCD40 | ~Rs 1,900 (Amazon.in via aggregator) https://www.cheapestinindia.com/price/co2-sensor-for | photoacoustic, 400-2000 ppm [V snippet] | Dummies emit no CO2; skip for scoring |
| MH-Z19C | Rs 3,539 zbotic https://zbotic.in/product/mh-z19c-ndir-infrared-carbon-dioxide-sensor-module/ ; Rs 2,431 robocraze (MH-Z19) | NDIR, 400-5000 ppm, 3 min warm-up [E] | Skip |

Radar through rubble: The 2019 Sensors review surveys microwave radars for finding people under rubble [V] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6650952/ . Lower frequencies penetrate better; clutter saturation dominates through walls. I found no source showing 24 GHz or 60 GHz hobby modules (LD2410/MR60) detecting breathing through debris. Hence: not verified; [J] do not rely on it.

Audio / TDOA: ESP-NOW time sync reported at tens of microseconds (+/-30 us OpenWiFiSync; ESP-NOW jitter up to ~100 us; one site's sub-10 us claim looks optimistic) [V snippet] https://hackaday.io/project/190427/log/217809 . 1 us = 0.34 mm of sound path, so 100 us = ~3.4 cm per node pair error [E arithmetic]. Fine for a 4 m arena in principle, but the real limit is noise from the robot's motors, which will swamp knock/voice detection while walking [J]. A practical approach is stop-and-listen.

## 5. Detection pipeline for heat and colour dummies

YOLO on Pi 5: Ultralytics docs give NCNN 67 ms vs PyTorch 299 ms per image for YOLO26n FP32 at 640, and ONNX YOLO11n 6.79 FPS on Pi 5 [V] https://docs.ultralytics.com/guides/raspberry-pi/ . So NCNN nano models are ~10-15 fps at 640 [E, derived from 67 ms; one blog claims 15-20 fps YOLOv8n/NCNN, unverified]. Reducing input to 320 should give ~3-4x [E]. A Hailo-8L gives roughly 10x on YOLOv8s (25-35 vs 2-3 fps, one blog) [V snippet], but costs Rs 7-9.5k, 15-19% of budget.

[J] Recommended pipeline (no AI HAT needed):
1. Thermal: MLX90640, subtract a running background (median of last ~30 frames), threshold at dummy temperature + margin, connected components, gate on blob size (>=3 pixels at working range), temperature (dummy range, not sunlit rubble), and temporal persistence (>=5 of 8 frames). Reject heat sources by shape/persistence: lamps are small and very hot (saturating), sunlit rubble is a large diffuse region.
2. RGB: HSV segmentation of the competition colour(s), morphological open, area and aspect ratio gating, in a ROI projected from the thermal blob (calibrate thermal-RGB homography once with a heated-foil target; 55 deg vs the 5 MP camera FoV).
3. Fuse: accept a victim when thermal OR colour blob persists AND, for "heat" dummies, thermal passes; for "colour" dummies, HSV passes. Score each with a confidence; confirm by stopping 1 s (stops motion blur and bounce).
4. Optional tiny model only for classifying RGB crops (e.g. NCNN YOLO11n at 320) if HSV false positives are too high on the venue's colours; collect ~300 venue images first.
5. Fire a "victim found" event with pose from the 2D grid; the robot returns later for pack delivery.

Unknown: what the actual dummy heat source is (hot water bottle, heating pad, etc.) and ambient temperature at the venue; MLX90640 may need emissivity/offset tuning.

## Recommended sensor set (cost) [J]
Keep: MLX90640 55 deg, RGB camera, 3x VL53L1X, BNO055. Add: 1x VL53L5CX (Rs 760-1,324). Optional: 110 deg MLX90640 (Rs 3,995-6,500) only if coverage is a problem. Optional show: LD19 (~Rs 7,500-8,000) for a true SLAM demo. Skip: radar, CO2, Hailo, stereo, Lepton.

## Open questions
- Pi 5 StereoSGBM fps, Depth Anything fps, RTAB-Map/KISS-ICP CPU: not found.
- Whether the rulebook requires a map or only victim location reporting.
- Arena surface and light conditions (ToF and thermal both affected by sunlight).
- Exact heat dummy source.

## Sources
- https://robocraze.com/products/smartelex-vl53l5cx-tof-image-sensor
- https://cdn.sparkfun.com/assets/6/e/3/0/6/vl53l5cx-datasheet.pdf
- https://robotools.in/shop/sensor/lidar-sensor/ldrobot-dtof-ld19-laser-ranging-sensor-360-omni-directional-lidar-uart-bus-with-12m-range
- https://thinkrobotics.com/collections/lidars-online
- https://zbotic.in/product/slamtec-rplidar-c1m1-r2-portable-tof-laser-scanner-kit-12m-range/
- https://probots.co.in/benewake-tf-luna-lidar-distance-sensor-8m-uart.html
- https://thepihut.com/products/time-of-flight-camera-for-raspberry-pi
- https://www.electropi.in/official-raspberry-pi-ai-hat-13-tops
- https://docs.ultralytics.com/guides/raspberry-pi/
- https://thinkrobotics.com/collections/thermal-cameras-online
- https://zbotic.in/product/waveshare-mlx90640-ir-array-thermal-imaging-camera-32x24-pixels-110-fov/
- https://vishaworld.com/products/7semi-mlx90640-ir-thermal-camera-breakout-110-fov-i2c
- https://thinkrobotics.com/es/products/mlx90641-ir-array-thermal-imaging-camera-55-fov-i2c-online
- https://zbotic.in/product/amg8833-ir-88-thermal-imager-array-temperature-sensor-module/
- https://zbotic.in/thermal-camera-module-fever-detection-and-electronics-debugging/
- https://probots.co.in/hlk-ld2410c-24ghz-mmwave-human-presence-sensor-bluetooth.html
- https://probots.co.in/hlk-ld2450-24ghz-mmwave-tracking-radar-sensor.html
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6650952/
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10820142/
- https://arxiv.org/pdf/2107.07243
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9506160/table/sensors-22-06903-t013
- https://www.mdpi.com/2079-9292/14/24/4822
- https://hackaday.io/project/190427/log/217809
- https://zbotic.in/product/mh-z19c-ndir-infrared-carbon-dioxide-sensor-module/
- https://www.cheapestinindia.com/price/co2-sensor-for
