# SHRAVAN Option B — R50 C-leg fabrication specification

Status: fabrication release candidate. Geometry is locked; the hip drilling pattern is intentionally on hold until the actual flange coupling and clamp are measured.

## 1. Locked finished geometry

| Feature | Requirement |
|---|---:|
| Quantity | 6 identical working legs + 2 recommended spares |
| Leg type | 180° RHex-style C-leg |
| Outer rolling radius | 50.00 mm |
| Chord, hip to toe | 100.00 mm |
| Outer arc length | 157.08 mm |
| Laminate width | 15.00 mm |
| Hip-to-120° thickness | 3.30 mm |
| Final 60° taper | linear, 3.30 to 1.65 mm |
| Tread zone | final 60° / 52.36 mm of outer arc near toe |
| Installed orientation | curved side rearward when toe-down; same part flipped for left/right |

The 50 mm dimension is the finished **outer rolling radius**, not the laminate centreline or mandrel radius. The forming mandrel surface varies from 46.70 mm at the hip/mid-arc to 48.35 mm at the toe so that the finished outer surface remains R50 despite the thickness taper.

## 2. Files in this package

- `leg_finished_R50_W15.step` and `.stl`: finished laminate without mounting holes or tread.
- `leg_forming_mandrel_R50_W25.step` and `.stl`: 25 mm-wide male forming tool with 5 mm trim allowance per side.
- `leg_profile_R50.dxf`: finished side profile in millimetres.
- `leg_fabrication_drawing.png`: dimensioned side view.
- `leg_and_mandrel_isometric.png`: visual identification of part versus tool.
- `leg_checks.json`: geometry, mesh integrity, volume, and estimated bare mass.
- `build_leg_package.py`: deterministic generator.

The STEP files are faceted AP203 fallbacks because build123d/OCP is unavailable in the current offline environment. Use the STL for printing the tool and the DXF/drawing for inspection; regenerate a native BREP before machining a metal mould.

## 3. Material system

- Reinforcement: approximately 200 g/m² woven E-glass cloth. Align one principal fibre direction along the arc and the other across the 15 mm width.
- Matrix: room-temperature laminating epoxy intended for structural glass-fibre layup. Do not substitute polyester body filler or five-minute epoxy.
- Tool: PETG printed mandrel, sealed and polished; use mould-release wax plus PVA or a compatible release film.
- Tread: 12–15 mm-wide, approximately 2 mm-thick rubber strip bonded only after the laminate passes inspection.
- Wear PPE specified by the resin and fibre suppliers: nitrile gloves, eye protection, sleeves, and particulate protection during trimming/sanding.

## 4. Determine the ply count with a coupon

Do not assume a universal cured-ply thickness. Fabric weight, weave, resin ratio, and compaction change the result.

1. Laminate a flat 10-ply coupon using the exact cloth, epoxy, peel ply, and compaction method planned for the legs.
2. Cure it per the epoxy data sheet and measure thickness at five points with a micrometer.
3. Cured ply thickness equals the average coupon thickness divided by ten.
4. Choose an even, symmetric base-ply count nearest 1.65 mm for the toe.
5. Add symmetric reinforcement plies to reach 3.30 mm from the hip through 120°.
6. Stagger reinforcement ply ends through the final 60° by roughly 8–12 mm; do not terminate all extra plies on one line.

With typical 200 g/m² cloth the result may be roughly 7–10 full-length plies and 14–20 plies at the hip, but the coupon measurement controls.

## 5. Mandrel printing and preparation

1. Print `leg_forming_mandrel_R50_W25.stl` on its side in PETG at 0.20 mm layers, at least six perimeters, six top/bottom layers, and at least 40% gyroid infill.
2. Confirm the tool is 25.0 mm wide and is not twisted. Reject it if the forming arc departs by more than 0.3 mm from the drawing.
3. Fill layer texture with a thin compatible surfacing coat, wet-sand progressively to at least 600 grit, then seal.
4. Apply multiple coats of mould-release wax and a compatible PVA/release film. Perform a small release test before the real layup.
5. Mark 0°, 120°, and 180° stations on both tool edges without scratching the forming face.

## 6. Layup and cure

1. Cut cloth strips about 25 mm wide and 170 mm long, keeping the primary fibre direction along the arc. Prepare all taper plies and label their positions before mixing resin.
2. Wet out each ply completely but remove excess resin. Fibre-rich dry zones and resin pools are both reject conditions.
3. Lay the full-length toe plies first, centred on the 25 mm tool. Add the hip reinforcement symmetrically and stagger the drops through 120–180°.
4. Cover with peel ply and compact using vacuum bagging or uniform shrink/compression tape. Avoid wrinkles on the outer rolling face.
5. Cure for the full resin-manufacturer schedule. Do not demould merely because the surface feels hard. Post-cure only if the epoxy data sheet requires it and the PETG tool can tolerate the temperature.
6. Demould without levering against the thin toe. Allow the laminate to reach full cure before drilling or proof testing.

## 7. Trim, finish, and tread

1. Trim both edges to 15.00 ± 0.25 mm using the centreline of the 25 mm tool allowance.
2. Round and seal exposed glass edges. Keep the outer rolling profile within R50 ± 0.5 mm.
3. Do not countersink the composite. Countersunk screw heads belong in the separate outer clamp plate.
4. Leave the hip blank undrilled until the real 6 mm flange coupling, its flange, and the outer clamp have been measured and a drilling jig has been generated.
5. After proof testing, key the final 52 mm of outer arc with 120-grit abrasive, clean it, and bond the rubber tread with a flexible adhesive compatible with cured epoxy and the selected rubber.

## 8. Hip stack and installation

The released stack from body outward is: 10 mm flange coupling whose flange acts as the inner clamp, 15 mm composite leg, then a 3 mm countersunk outer clamp plate. The leg is a friction-clamped laminate in the current CAD; there is no released hole pattern in the finished-leg model.

Before drilling, record the real coupling flange diameter, thickness, screw pattern, screw-head diameter, and available edge distance. If the selected coupling requires holes through the laminate or a straight mounting tang, stop and update the CAD plus the full-sweep clearance check.

Install all six legs with the C curvature rearward in the toe-down datum. Left and right use the same laminate turned over; do not manufacture mirrored curvature variants.

## 9. Acceptance checks for every leg

| Check | Acceptance |
|---|---|
| Width | 15.00 ± 0.25 mm |
| Outer rolling radius | 50.0 ± 0.5 mm |
| Hip/mid thickness | 3.30 ± 0.20 mm |
| Toe thickness | 1.65 ± 0.15 mm |
| Twist across width | ≤ 0.5 mm over the chord |
| Surface | no dry fibre, delamination, sharp voids, cracks, or exposed unsealed edge |
| Six-leg stiffness match | toe deflection under the same 2 kg hanging load within ±10% of the six-leg mean |

Proof-test one sacrificial/process-qualification leg first. Clamp it in the production-style fixture and apply a gradually increasing 80 N toe load in the expected working direction. Hold for ten seconds, release, and reject the process if there is cracking, delamination, clamp slip, or more than 1 mm permanent set. Use a guard and stay out of the failure plane.

## 10. Important mass note

The CAD laminate volume predicts roughly 13 g at 1.80 g/cm³ before tread and adhesive. The robot mass model retains a conservative 35 g per leg. Weigh every finished leg; use the measured masses and CG positions in the final robot mass calculation.

## 11. Fabrication hold points

- Do not drill the hip until the actual coupling/clamp dimensions are entered.
- Do not make all eight legs before one coupon and one qualification leg pass.
- Do not print the full robot body until the real Rhino motor measurements and side-wall test slice pass.

