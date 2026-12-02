# CAD follow-up: switch to option B (locked 2 Dec)

Your report and script were useful, thanks. We've decided on **option B, no gears**. Please update `shravan_cad.py` and rerun it.
The spec (`SHRAVAN_PoC_Spec_v2.md`, updated tonight) has all the numbers.

## Why not C-fixed
- Your model puts the Rhino's 3 mm boss inside the body. On the real motor, the boss is on the mounting face and sits **in the wall's shaft hole** (the face bolts to the inside of the wall). So each motor takes only **92.5 mm** inside the body, and every option gains 6 mm of motor gap.
- With that, B fits at a 196 mm body, **292 mm overall (8 mm margin)**, with no gears.
- C-fixed would add 3 steel gear pairs, 3 shafts, 6 bearings and accurate bearing seats, for a 2 mm margin. Its 40 mm gear on the hip axis also cuts 3 mm into the floor.
- I simulated B (15 mm legs × 3.3 mm thick, middle legs 20 mm further out, 5 kg) on flat ground, 5 and 7 cm rubble and a 6 cm step: it walks the same as C, with no leg collisions, typical torque ~5 kg·cm and peak 34.

## Changes to make
1. New released option: body **196**, leg width **15**, leg thickness **3.3 → 1.65**, middle offset **20**, motors coaxial and facing each other, no gears.
2. Motor model: mounting face on the inner wall surface, boss inside a Ø20.5 hole in the wall, shaft 12 mm past the boss. Opposing motor gap should come out at **5 mm**.
3. Leg stack per side: flange coupling 10 mm (**its flange is the inner clamp plate**), then leg 15, then outer clamp plate 3 with **countersunk** screws. Report the overall width with and without button-head screws.
4. Raise the deck about **8–10 mm** (pods were 0.63 mm below it). Recheck the mast top and the folded height.
5. Floor: add a **1–2 mm pocket** under each encoder (it currently touches the floor at 0.0 mm).
6. Rear opening **84 × 70** (your fix, keep it).
7. Encoder cable: rotate each motor (the PCD-26 holes allow 90° steps) so the cable exits **up or outward**, never toward the facing motor. Reserve 15 mm for the connector and its bend.
8. Folded pose: front legs fold back (bulge up), rear and middle legs fold forward (bulge down). Check the robot rests on four arcs with its CG between them, i.e. it doesn't tip.
9. Mass: add couplings, clamps, servo, ESP32, bucks, ~150 g wiring, sensors, fasteners and the 2nd battery. Report the realistic total (expected ~5 kg) and the CG/tripod margin. If you can, try 2.5 mm walls with ribs to bring the 930 g shell down.
10. Please label which checks are geometric and which are formulas. (The current "198,376 states" loops compute a constant, which is fine as a bound but shouldn't be reported as a sweep.)

## Before printing the body
- Measure one real Rhino with calipers: total length, boss diameter and height, PCD, and where the cable exits. Put the numbers in the parameters.
- Print a test slice first: one side wall with a motor seat, coupling and leg clamp.

## Send back
The updated `cad_report.md`, 4 renders, and the STLs for the body, leg clamp, middle stem and leg mandrel (R50, 15 mm wide).
Don't change the motor, R50 or the 120 mm hip spacing. Don't order anything.
