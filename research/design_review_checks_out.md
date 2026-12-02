## 1. Gait speed: stride per revolution
- checks.py assumed advance per revolution = pi*R*0.7 = 143 mm; the geometric maximum for a C-leg is 2R = 130 mm (notes/B-locomotion.md: stride = 2R sin(phi/2) per stance).

| leg rpm | stance sweep | stride (mm) | v, no slip (m/s) | v, 30% slip (m/s) |
|---|---|---|---|---|
| 45 | 60 deg | 65 | 0.049 | 0.034 |
| 45 | 90 deg | 92 | 0.069 | 0.048 |
| 45 | 120 deg | 113 | 0.084 | 0.059 |
| 50 | 60 deg | 65 | 0.054 | 0.038 |
| 50 | 90 deg | 92 | 0.077 | 0.054 |
| 50 | 120 deg | 113 | 0.094 | 0.066 |
| 58 | 60 deg | 65 | 0.063 | 0.044 |
| 58 | 90 deg | 92 | 0.089 | 0.062 |
| 58 | 120 deg | 113 | 0.109 | 0.076 |

rpm needed for 0.10 m/s with 30% slip: 60 deg sweep -> 132 rpm, 90 deg sweep -> 93 rpm, 120 deg sweep -> 76 rpm

## 2. Mission time vs real speed (checks.py v2 model: 14.67 m path, 4 turns x 3 s, 15 s scan, 24 s approaches, 45 s deliveries)
| speed (m/s) | mission time (s) |
|---|---|
| 0.120 | 218 |
| 0.100 | 243 |
| 0.080 | 279 |
| 0.070 | 306 |
| 0.065 | 322 |
| 0.060 | 340 |
| 0.050 | 389 |
- Minimum speed to finish in 300 s: 0.072 m/s; to finish by the 285 s time-manager cut-off: 0.078 m/s.

## 3. Pins needed on the single classic ESP32 gait board
- BTS7960 RPWM+LPWM, 6 drivers: 12
- quadrature encoders A/B, 6 hips: 12
- Hall index, 6 hips: 6
- BTS7960 IS current sense (ADC1 only while ESP-NOW/WiFi runs): 6
- I2C to IMU: 2
- UART to Pi: 2
- magazine servo: 1
- occupancy sensor: 1
- break-beam: 1
- status LED + kill-sense: 2
- Total: 45 pins. A classic ESP32 has about 25-28 usable GPIOs (some input-only, some strapping, UART0 used for flashing).

## 4. Mass budget (typical part weights, estimate; check each listing)
- 6 x 37 mm 545-class gearmotors @ ~225 g: 1350 g
- 3 pods @ 245 g (v2 Daruma, water + ballast): 735 g
- PETG chassis, magazine, sensor head: 350 g
- 3S 3000 mAh LiPo: 230 g
- 6 x BTS7960 modules @ ~35 g: 210 g
- 6 glass-fibre legs + hubs: 340 g
- Pi 5 + cooler, camera, thermal, ToFs, ESP32: 200 g
- wiring, buck, fuse, connectors, servo, chute: 200 g
- Total about 3615 g against the report's 3,300 g target. Pods alone are 20% of the robot.
- Level-walk hip torque at 3.62 kg, R65: 0.77 N.m (7.8 kg.cm); climbing ~2x: 15.7 kg.cm.

## 5. Leg laminate stress and stiffness sensitivity
- Mid-arc section modulus Z = b t^2/6 = 20.8 mm^3; static M = 741 N.mm -> bending stress 36 MPa; at 2x (climbing) 71 MPa; at 3x (landing/impact) 107 MPa.
- If E = 20 GPa instead of 20: graded stiffness 0.89 N/mm, deflection under 11.4 N = 13 mm (proposal: 12.8 mm).
- If E = 15 GPa instead of 20: graded stiffness 0.67 N/mm, deflection under 11.4 N = 17 mm (proposal: 12.8 mm).
- If E = 12 GPa instead of 20: graded stiffness 0.53 N/mm, deflection under 11.4 N = 21 mm (proposal: 12.8 mm).
