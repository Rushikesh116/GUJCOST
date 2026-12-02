# CAD brief — SHRAVAN PoC layout check (for Rushikesh's Claude)

Read `SHRAVAN_PoC_Spec_v2.md` first; it holds all decisions and the reasons. This brief is only the CAD task.
Goal tonight: a parametric 3D assembly that proves (or disproves) the layout fits and nothing collides, **before parts are ordered**. Report numbers, not opinions.

## Tools
- Python CAD in code: **build123d** (preferred) or CadQuery. Export STEP (assembly) and STL (parts).
- Collision/clearance checks: `trimesh` (+ `python-fcl` or `manifold3d`) on the exported meshes, or OCP distance queries in build123d.
- All dimensions as named parameters at the top of one file, so a change (e.g. leg radius 50 → 48) regenerates everything.
- Reference design to look at (open source, same concept, ~1.5× smaller): github.com/robomechanics/MiniRHex — note its middle legs "extend out further" and legs face curved side to the rear.

## Coordinates
x forward, y left, z up, origin on the ground under the body centre. Units mm.

## Parts to model (use these numbers as parameters)
| Part | Geometry |
|---|---|
| Body shell | 284 L × 209–214 W (try both) × 155 H, walls 3–4 mm, bottom face at z = 80 |
| Hips | x = −120, 0, +120 on both sides, z = 100 (20 mm above body bottom), left/right directly opposite |
| Motor ×6 (Robokits Rhino RMCS-5031) | coaxial with hip, along y, inside body. From mounting face inward: boss Ø20 × 3, gearbox Ø32 × 38, motor Ø27.6 × 38, encoder cap Ø~34 × 16.5 (total 95.5). Encoder cable exits **sideways** at the rear: reserve 5 mm. Face mount 4 × M3 on PCD 26 directly on the wall. Shaft Ø6 D, 12 mm past the boss |
| Coupling ×6 | 6 mm flange coupling, outside the wall: parameter `cpl_len` = 10, `cpl_dia` = 22 |
| C-leg ×6 | semicircle, radius **R = 50** (parameter), laminate 20 wide (y) × thickness 3 at hip → 3 at mid-arc → 1.5 at toe. Hip at one end, toe at the other. When standing, toe directly below hip and the **curved side faces the rear** |
| Middle legs | same leg, but mounted on a **25 mm offset stem** so the leg plane is 25 mm further out than front/rear. Everything within the front/rear leg plane near the middle hip must stay within **r ≤ 9 mm** of the hip axis (slim stem, not the coupling) |
| Leg clamp | two plates sandwiching the leg's hip end, bolted to the coupling flange; parameter thickness 3 each |
| Pods ×3 | tumbler: Ø60 × 80, lying sideways (axis along y) in a row along the centreline, z from 125 to 195, sloping ~5° down to the rear, exiting through a 70 × 70 opening in the rear wall |
| Servo gate | MG90S 23 × 12 × 29 at the rear opening |
| Battery | 3S 2200: 105 × 34 × 24 (parameter), front of the magazine |
| Deck (z 195–235) | Raspberry Pi 5 with active cooler 85 × 56 × 25; ESP32-S3 DevKitC 69 × 26 × 15; Cytron MDD10A × 3 — **look up the real board size** (about 84 × 62); 5 V 5 A buck 60 × 30 × 20; small buck 25 × 20 × 10 |
| Camera mast | front, top: MLX90640 board ~25 × 25 and Pi camera 25 × 24, top of mast at z = 280, tilted 12° down |
| Distance sensors | VL53L1X boards 13 × 18: one front, one each side |

## Checks to run and report
1. **Leg sweep collisions**: rotate every leg 0–360° in 2° steps (all combinations for neighbouring pairs on the same side, and each leg vs the body, couplings, stems, brackets). Report the **minimum clearance** for each pair. Pass = ≥ 5 mm (legs flex).
2. **Static box**: overall size with legs (a) standing toe-down and (b) folded flat (chords horizontal). Pass = (b) within 300 × 300 × 300.
3. **Width options** — build and report overall width for each:
   - A: 20 mm legs, 25 mm middle offset, motors facing each other (expected ~319)
   - B: 15 mm legs, 18 mm middle offset (expected ~295–299)
   - C: 20 mm legs, 25 mm offset, plus a 1:1 spur-gear offset (module 1.5, ~36 mm centre distance) moving one motor of each front/rear pair up, so the two motors overlap in y. Report width and any new interferences.
4. **Internal fit**: no part-to-part overlaps inside the body; motors in each opposing pair need ≥ 3 mm gap end to end.
5. **Pod path**: a 60 × 80 pod leaving the rear opening and falling to the ground clears both rear legs at every leg angle (≥ 10 mm).
6. **Mass and CG**: assign masses (motor 300 g each, pods 210 g each, battery 180 g, Pi 50 g, drivers 60 g each, legs 35 g each, shell from volume × PETG 1.27 g/cm³). Report total mass and CG (x, y, z). Check CG lies inside the tripod support triangle with ≥ 20 mm margin.
7. **Leg ground clearance**: body bottom height when standing (should be 80) and the lowest point of anything else.

## Deliverables
- `shravan_cad.py` (single parametric script), `shravan_assembly.step`, part STLs.
- PNG renders: top, side, front, isometric.
- `cad_report.md` with a table of every check above: value, pass/fail.
- A one-paragraph recommendation: which width option to build.

## Do not
- Do not change the motor, leg radius, or hip spacing on your own; if a check fails, report the number and propose the smallest change.
- Do not order anything.
