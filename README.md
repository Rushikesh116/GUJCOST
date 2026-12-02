# SHRAVAN — GUJCOST Robofest 6.0

SHRAVAN is a compliant-legged humanitarian rescue hexapod developed for the
GUJCOST Robofest 6.0 senior-level ABR-II track. It carries and releases
self-righting water pods while remaining inside the competition inspection
envelope in its folded-leg pose.

## Start here

- `SHRAVAN_PoC_Spec_v2_updated.md` is the current mechanical specification.
- `CAD_Brief_for_Rushikesh.md` defines the seven CAD checks.
- `cad_report.md` contains the latest measured results and design decisions.
- `shravan_assembly.step` is the complete assembly model.
- `renders/` contains top, side, front, and isometric views.
- `parts/` contains individual printable STL masters.
- `shravan_cad.py` regenerates the model, checks, report, and renders.

## Regenerate the CAD package

Use Python 3.12 or newer. For a native BREP STEP export, install `build123d`.
Matplotlib is required for the PNG renders.

```bash
python shravan_cad.py
```

If `build123d` is unavailable, the script records the limitation in
`cad_report.md` and produces a faceted AP203 STEP fallback.

## Current released layout

The checked direct-drive Option B layout preserves the locked Robokits Rhino
RMCS-5031 motor, 50 mm C-leg radius, and 120 mm hip spacing. It uses a 196 mm
body, 15 mm legs, a 20 mm middle-leg offset, and no gears. Its parked envelope
is 284 × 292 × 230 mm with countersunk outer clamps. Read `cad_report.md`
before manufacturing; the full-body print is on hold until one real Rhino is
measured with calipers and a motor-seat test slice is fitted.

## Project structure

- `code/` — decision logic and tests
- `research/` — calculations, BOM, sources, and design reviews
- `cad/` — earlier CAD development files
- `parts/` — generated part STLs
- `renders/` — generated model previews
