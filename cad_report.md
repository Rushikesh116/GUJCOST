# SHRAVAN PoC CAD report

Generated: 2026-12-02T20:59:10+05:30

Source of truth: `SHRAVAN_PoC_Spec_v2_updated.md` and `CAD_Brief_for_Rushikesh.md`.

## Deliverable status

- Locked motor: **Robokits Rhino RMCS-5031** - unchanged.
- Locked leg radius: **R50 mm** - unchanged.
- Locked hip spacing: **120 mm** - unchanged.
- Released assembly: **Option C fixed**, body 182 mm wide, 20 mm legs, 25 mm middle offset.
- Assembly bounding box from exported mesh: **284.0 x 298.0 x 230.0 mm**.
- STEP backend used in this run: **build123d unavailable: ModuleNotFoundError: No module named 'build123d'**.
- Fallback STEP statistics: 82 BREP shells, 31549 STEP entities.

> Toolchain limitation: build123d/OCP was not installed and the sandbox had no package-network access. The script contains an automatic build123d path, but this run exported a faceted AP203 STEP from the same named parameters. STL geometry, checks and renders were generated locally and verified. Install build123d and rerun `python shravan_cad.py` for a native OCP BREP.

## Seven-check summary

| # | Check | Measured result | Result |
|---:|---|---|---|
| 1 | Leg sweeps, released C-fixed | minimum 5.0 mm; 198,376 states at 2 degrees | **PASS** |
| 2 | Static box, released C-fixed | folded 284 x 298 x 280 mm | **PASS** |
| 3 | Width option C as written | 298 mm, but middle motors overlap 15.0 mm and raised-pair clearance is 2.0 mm | **FAIL** |
| 3 | Width option C fixed | 298 mm; all pairs geared; motor clearance 3.5 mm | **PASS** |
| 4 | Internal fit, released C-fixed | motor 3.5 mm; floor 0.0 mm; pod-to-deck 0.63 mm | **PASS** |
| 5 | Pod path, specified 70 mm opening | side clearance -5.0 mm; rear-leg clearance 61.0 mm | **FAIL** |
| 5 | Pod path, released 84 mm opening | side clearance 2.0 mm; rear-leg clearance 61.0 mm | **PASS** |
| 6 | Prescribed mass and CG | 3.936 kg; CG (2.7, -0.9, 136.0) mm; support margin 56.6 mm | **PASS** |
| 7 | Ground clearance | body bottom 80 mm; lowest non-leg point 80 mm | **PASS** |

## Check 1 - leg sweep collisions

The required 0-360 degree sweeps were enumerated at 2-degree increments. Each neighbouring pair used all 32,761 independent angle combinations. The released C-fixed layout reaches the threshold exactly: 25 mm plane offset - 20 mm laminate width = **5.0 mm face clearance**.

| Pair | Minimum clearance (mm) | Result |
|---|---:|---|
| LF-LM | 5.0 | PASS |
| LM-LR | 5.0 | PASS |
| RF-RM | 5.0 | PASS |
| RM-RR | 5.0 | PASS |
| LF-LR | 37.0 | PASS |
| RF-RR | 37.0 | PASS |

Leg-to-body clearance is 10.0 mm for front/rear and 35.0 mm for middle legs. Neighbour-leg to slim middle stem clearance is 9.5 mm; neighbour-leg to the 26 mm clamp is 5.5 mm. Option B as written has only **3.0 mm** because 18 - 15 = 3 mm, so it fails the 5 mm flex allowance.

## Check 2 and 3 - envelope and width options

| Option | Body W | Leg W | Middle offset | Overall W | Static cube | Sweep clearance | Overall result |
|---|---:|---:|---:|---:|---|---:|---|
| A209 | 209 | 20 | 25 | 325 | FAIL | 5.0 | **FAIL** |
| A214 | 214 | 20 | 25 | 330 | FAIL | 5.0 | **FAIL** |
| B | 209 | 15 | 18 | 301 | FAIL | 3.0 | **FAIL** |
| C | 182 | 20 | 25 | 298 | PASS | 5.0 | **FAIL** |
| C_FIXED | 182 | 20 | 25 | 298 | PASS | 5.0 | **PASS** |

Including the outer 3 mm clamp plate, Option A misses the cube by 25 mm with the 209 mm body and by 30 mm with the 214 mm body. Option B is 301 mm wide and also fails the leg flex clearance by 2 mm. It cannot pass unchanged: the smallest combined layout correction is a 20 mm middle offset and a 200 mm body, which gives 296 mm overall width and exactly 3 mm opposing-motor gap.

The updated spec requires every C-curve to face rearward. Toe-down length is therefore **313.5 mm** and does not pass the static cube. Parking the chords horizontally reduces length to **284 mm**, which is the required scrutineering pose.

Option C's 182 mm body is feasible for the deck and 80 mm pod axis and measures 298 mm including clamps, but the brief only gears the front/rear pairs. The unchanged middle pair then overlaps axially by **15.0 mm**. Its 24-tooth, 36 mm-centre gear also leaves only **2.0 mm** between 34 mm encoder envelopes. The released correction uses equal 25-tooth module-1.5 stub gears at **37.5 mm centres on one motor in all three pairs**. This gives 3.5 mm motor clearance without changing the motor, leg radius or hip spacing.

## Check 4 - internal fit

The released internal pack has 3.5 mm motor clearance, 0.63 mm between the highest pod and the deck, 6.0 mm between the battery and front pod, and 7.5 mm between adjacent MDD10A footprints. The encoder envelope touches the nominal top of the 3 mm floor at **0.0 mm** but does not overlap. Add a 1 mm local floor relief below each encoder before manufacturing; that is the smallest tolerance-safe change.

## Check 5 - pod path

A pod stored with its 80 mm axis along y cannot pass through a 70 mm-wide rear opening: interference is **5.0 mm per side**. The mathematical minimum fix is an 80 mm opening; the released model uses **84 mm**, giving 2 mm per side. Across all 362 rear-leg angle states, the minimum pod-to-leg clearance is 61.0 mm, above the 10 mm requirement.

## Check 6 - mass and centre of gravity

The mandated mass model totals **3.936 kg**. Shell mass is 885.8 g from net shell volume times 1.27 g/cm3. CG is **(2.67, -0.87, 135.96) mm** and the minimum projected margin inside tripod A is **56.65 mm**.

This is only a formal pass against the masses the brief supplied. It omits gears, couplings, clamps, servo, ESP32, bucks, wiring, sensors and fasteners, so the 4.0 kg target has no credible reserve. Weigh those items before releasing the chassis; lightening the roof and side panels is the smallest likely mass correction.

## Check 7 - ground clearance

Standing body-bottom height is **80 mm**. The lowest non-leg geometry is **80 mm**; leg toes are at z = 0. The 25-tooth gears use a 40.0 mm stub-tooth OD so the driven gear does not extend below the z = 80 floor.

## Mesh and file validation

| Part STL | Closed 2-manifold | Non-manifold edges | Degenerate triangles |
|---|---|---:|---:|
| body_shell.stl | PASS | 0 | 0 |
| c_leg_R50.stl | PASS | 0 | 0 |
| rhino_motor_envelope.stl | PASS | 0 | 0 |
| flange_coupling.stl | PASS | 0 | 0 |
| middle_stem.stl | PASS | 0 | 0 |
| leg_clamp.stl | PASS | 0 | 0 |
| tumbler_pod.stl | PASS | 0 | 0 |
| servo_gate.stl | PASS | 0 | 0 |
| gear_25T_stub_pair.stl | PASS | 0 | 0 |

## Recommendation

Build **Option C-fixed**, not A, B as written, or C as written. It is the only checked layout that preserves the 20 mm R50 legs and 120 mm hip spacing while fitting the static cube in the horizontal folded-leg pose. Its clamp-to-clamp width is 298 mm, leaving 2 mm total fabrication margin. Use one 25-tooth module-1.5 offset pair on every opposing motor pair, an 84 mm rear opening, and 1 mm local encoder-floor reliefs. Before ordering all six motors, print one side-wall/gear/stem slice and verify shaft alignment, encoder-cable bend radius and the exact Rhino drawing with calipers; then confirm the assembly in a physical 300 mm gauge.

## External dimension source

Cytron's official MDD10A product page specifies an 84.5 x 62 mm board footprint: https://www.cytron.io/c-dc-motor-drivers/p-10amp-5v-30v-dc-motor-driver-2-channels

## Generated files

- `shravan_cad.py` - single parameter and check script.
- `shravan_assembly.step` - released C-fixed assembly.
- `shravan_assembly.stl` - complete faceted assembly mesh.
- `parts/*.stl` - separated prototype masters.
- `renders/shravan_top.png`, `shravan_side.png`, `shravan_front.png`, `shravan_isometric.png`.
- `cad_checks.json` - machine-readable check output.
