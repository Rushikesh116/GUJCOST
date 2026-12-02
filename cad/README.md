# SHRAVAN v3 concept CAD

This folder contains a dependency-free parametric 3D model of the GUJCOST rescue robot. Run:

```sh
python3 shravan_v3.py
```

The generator writes coloured OBJ assemblies, STL assemblies, printable master geometry and a preview into `output/`. Units are millimetres.

## What this revision fixes

- The 3 x 70 mm pods are arranged longitudinally in isolated compliant cradles; they no longer consume the body's full width.
- The chute is stowed inside the 300 mm scrutineering cube and only extends after the robot stops. Its deployed mouth is 160 mm from the centreline, beyond the leg sweep, and guides the pod base-first.
- The battery is low and central. Six crossmembers carry motor reaction loads directly across the chassis instead of through a printed wall.
- The sensor head has a TPU bumper and separates camera, thermal and forward-down depth apertures.
- The pod has a flattened 44 mm contact patch to reduce rolling on a slope while retaining the low, ballasted Daruma body.
- R65 legs use a graded radial thickness, a local keyed hip block and a replaceable TPU toe.

## Files to open

- `output/shravan_v3_stowed.obj`: coloured complete assembly inside its static competition envelope.
- `output/shravan_v3_deployed.obj`: mission configuration with the chute extended.
- `output/*.stl`: neutral mesh versions for slicers and CAD import.
- `output/parts/`: leg, pod and chute masters for prototyping.
- `output/design_checks.json`: generated dimensions and envelope check.
- `output/shravan_v3_preview.svg`: quick visual preview.

## Important engineering status

This is a detailed layout model, not a fabrication release. It deliberately does not fake vendor-specific hole patterns, bearings, keyed shafts, fasteners, wiring bends or wall thicknesses before the exact purchased parts are measured. Freeze those interfaces only after the following physical gates:

1. Measure the chosen 545 gearmotor, encoder, shaft and mounting-hole pattern; replace the generic motor cylinders with those dimensions.
2. Weigh the complete stack and verify the centre of gravity with three wet pods. Target 3.3 kg; do not exceed the 3.5 kg torque calculations without re-running them.
3. Break-test composite coupons and one full R55/R65 leg. Select the radius and ply schedule from measured stiffness, fatigue and rubble speed.
4. Perform 50 chute cycles and 50 pod drops on the actual rubble. Verify no leg contact, no double-release, and at least 49 successful self-rights.
5. Check the stowed physical robot in a rigid 300 mm cube and test tip recovery with a dummy mass before installing expensive electronics.

The assembled STL contains multiple named solids and is intended for visual review. Manufacture the separated master parts only after adding the measured interfaces in a full CAD package such as FreeCAD, Fusion 360 or Onshape.
