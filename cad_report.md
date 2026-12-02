# SHRAVAN PoC CAD report — locked Option B

Generated: 2026-12-02T22:03:28+05:30

Sources: `SHRAVAN_PoC_Spec_v2_updated.md`, `CAD_Brief_for_Rushikesh.md`, and `CAD_Followup_for_Rushikesh.md`.

## Released configuration

- Body: **196 mm** outer width; 2.5 mm ribbed panels with 3.0 mm local motor seats.
- Legs: **R50, 15 mm wide, 3.30 to 1.65 mm thick**.
- Hip spacing: **120 mm**; middle-leg plane offset: **20 mm**.
- Drive: six unchanged **Robokits Rhino RMCS-5031** motors, coaxial direct drive, **no gears**.
- Countersunk clamp envelope: **284 × 292 × 230 mm**.
- With 2.5 mm button-head protrusion per side: **297 mm wide**.
- Exported parked assembly mesh bounding box: **284.0 × 292.0 × 230.0 mm**.

> STEP backend: **build123d unavailable: ModuleNotFoundError: No module named 'build123d'**. The fallback contains 87 faceted BREP shells and 29175 entities. Native build123d/OCP was unavailable in this offline run.

## Seven-check summary

| # | Type | Result | Status |
|---:|---|---|---|
| 1 | Formula: exact swept-envelope bounds | minimum clearance 5.00 mm | **PASS** |
| 2 | Geometry: folded box and four-arc support | 284 × 292 × 230 mm; support margin 42.0 mm | **PASS** |
| 3 | Formula + assembly geometry | motor gap 5.0 mm; no gears | **PASS** |
| 4 | Formula + geometry: internal clearances | encoder pocket 2.0 mm; cable clashes 0 | **PASS** |
| 5 | Geometry/formula: pod path | 84 mm opening gives 2.0 mm/side; rear-leg clearance 68.0 mm | **PASS** |
| 6 | Formula: realistic mass and CG | 4.913 kg; tripod margin 51.2 mm | **PASS** |
| 7 | Geometry/formula: ground clearance | lowest non-leg point 80.0 mm | **PASS** |

## 1. Full-rotation leg clearance

No dummy angle-count is reported. Rotation cannot change separation between parallel leg planes, so the 0–360° lower bound is exact: 20 mm middle offset minus 15 mm laminate width equals **5.0 mm**. Same-plane front/rear legs use the conservative swept-disc envelope.

| Pair | Clearance (mm) | Method | Status |
|---|---:|---|---|
| LF-LM | 5.00 | exact lateral-plane bound | PASS |
| LM-LR | 5.00 | exact lateral-plane bound | PASS |
| RF-RM | 5.00 | exact lateral-plane bound | PASS |
| RM-RR | 5.00 | exact lateral-plane bound | PASS |
| LF-LR | 36.70 | swept-disc envelope bound | PASS |
| RF-RR | 36.70 | swept-disc envelope bound | PASS |

## 2. Folded envelope and stability

Front legs fold rearward with the bulge up. Rear and middle legs fold forward with the bulge down, producing four arc contacts. The realistic CG projection is (8.03, 0.00) mm and lies inside that support polygon by **41.97 mm**.

Toe-down length remains **313.6 mm**, so only the specified folded pose fits the static inspection cube.

## 3. Width and direct-drive motor fit

Each Rhino contributes **92.5 mm** inside the body. The 3 mm boss occupies the Ø20.5 mm wall hole and is not counted as inboard length. At the 3 mm motor seats, the opposing gap is 196 − 6 − 2×92.5 = **5.0 mm**.

The leg stack is the 10 mm flange coupling/inner clamp, 15 mm leg, and 3 mm countersunk outer clamp. Overall width is **292 mm** countersunk and **297 mm** with 2.5 mm button heads. Gears, added shafts, and bearings are removed.

## 4. Internal fit and cable routing

The deck bottom was raised to **204 mm**, creating **9.63 mm** above the highest pod while keeping the mast at 280 mm. A 1.5 mm local floor pocket gives **2.0 mm** encoder clearance.

Every motor is clocked so its cable exits horizontally along x into an inter-hip bay. All six **15 mm** connector/bend keep-outs were tested against every non-source part: **456 comparisons, 0 clashes**.

Both batteries are now assembly geometry on a 3 mm bridge tray: battery 1 spans z=121–145 mm and battery 2 spans z=145–169 mm. Clearance is **6.0 mm** to the front pod, **2.5 mm** to the front wall, and **1.0 mm** below the tray to the front motors.

The Pi cooler top remains at z=232.0 mm, but the roof now has an open **60 × 50 mm** section above it, removing the former 0.5 mm intake restriction.

## 5. Pod path

The original 70 mm opening still fails by 5.0 mm per side. The retained **84 × 70 mm** opening passes with 2.0 mm lateral and 5.0 mm vertical clearance per side.

## 6. Realistic mass and CG

The expanded estimate is **4.913 kg**, including two batteries, six couplings, six outer clamps, servo, ESP32, both bucks, 150 g wiring, sensors, fasteners, and the parts in the original model. The ribbed 2.5 mm panel shell estimate is **870.2 g** (770.2 g panels plus 100 g ribs).

CG is (8.03, 0.00, 131.08) mm. Tripod-A projected margin is **51.20 mm**. The old 4 kg aspiration is **FAIL**; validate the estimate by weighing real components.

## 7. Ground clearance

Body bottom and lowest non-leg geometry are both **80.0 mm** above ground. With no gears, nothing projects below the motor/coupling line.

## Mesh validation

| STL | Closed manifold | Non-manifold edges | Degenerate triangles |
|---|---|---:|---:|
| body_shell.stl | PASS | 0 | 0 |
| c_leg_R50.stl | PASS | 0 | 0 |
| leg_mandrel_R50_W15.stl | PASS | 0 | 0 |
| rhino_motor_envelope.stl | PASS | 0 | 0 |
| flange_coupling.stl | PASS | 0 | 0 |
| middle_stem.stl | PASS | 0 | 0 |
| leg_clamp.stl | PASS | 0 | 0 |
| tumbler_pod.stl | PASS | 0 | 0 |
| servo_gate.stl | PASS | 0 | 0 |

## Mandatory pre-print hold point

**Do not print the body yet.** Measure one real Rhino with calipers and replace the provisional parameters for total length, boss diameter, boss height, PCD, and cable-exit location. Then print one side-wall test slice containing a motor seat, coupling, and outer leg clamp before committing to the full chassis.

## Generated files

- `shravan_cad.py` — Option B parametric model and checks.
- `shravan_assembly.step` and `shravan_assembly.stl` — complete parked assembly.
- `parts/body_shell.stl`, `parts/leg_clamp.stl`, `parts/middle_stem.stl`, `parts/leg_mandrel_R50_W15.stl` — requested masters.
- `renders/shravan_top.png`, `shravan_side.png`, `shravan_front.png`, `shravan_isometric.png`.
- `cad_checks.json` — machine-readable results.
