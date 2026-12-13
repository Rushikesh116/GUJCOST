# SHRAVAN: looks package for Rushikesh (11 Dec 2026)

You're restyling **how the robot looks**. The mechanics, electronics and leg design are fixed. This file tells you what you can change freely and what has to stay where it is, so your design still bolts together, fits the competition box and prints.

When you're done, send back **STEP files** of the parts you changed. Nayan will run the clearance check on them before anything is printed.

## What's in the folder

| File | What it is |
|---|---|
| `SHRAVAN_full_robot.step` | **Open this first.** The whole robot, every part named, in its real position |
| `editable/*.step` (+ `.stl`) | The 11 printed outer parts you can restyle (list below) |
| `context/SHRAVAN_inside_and_legs.step` | Everything else (motors, legs, clamps, boards, batteries, pod magazine…), only as a **keep-out reference**. Don't edit these |

Units are **mm**. Axes: **X forward, Y left, Z up**. The ground is at Z = 0, and the robot is centred on X = 0, Y = 0. Works in Fusion 360, SolidWorks, Onshape, FreeCAD, etc. If the parts import scattered or tiny, check the import units are mm.

## The parts you can restyle (`editable/`)

| Part | What it does | Notes |
|---|---|---|
| `body_tub_v2` | Floor + 4 walls, one print | The main canvas. Rounded corners, SHRAVAN lettering, gussets inside |
| `roof_hatch_v2` | Removable lid, honeycomb | Drops in flush, 4 thumb screws |
| `rear_cover_v2` | Fixed lid between the consoles | Flush, 2 screws |
| `rear_console_L` / `_R` | Boxes in the rear corners | Left one holds the 2 XT60 power plugs (MOT, ELEC) + switch knock-out |
| `front_beam`, `camera_mast` | Beam across the front top; post holding the camera | |
| `hatch_latch_block_L` / `_R` | Blocks the hatch front rests on | |
| `skid_strip_front` / `_rear` | Rub strips low on the front and rear walls | |

## Freely changeable

- Surface patterns, textures, grooves, chamfers, fillets, embossed/engraved graphics, lettering style and placement (keep "SHRAVAN" somewhere visible on both sides).
- The honeycomb on the hatch: another vent pattern is fine as long as the **open area stays about the same** (it cools the Pi and the motor drivers).
- The shape of the consoles, beam and mast, **outside** their mounting faces and holes.
- Splitting a part into several prints, or merging parts, if it still assembles.
- **The front wall is reserved for the team logo** (coming). Leave a clear flat area about 120 × 70 mm in the middle of it.

## Must stay exactly as it is

1. **All holes and their positions.** On each side wall at the 3 hips (X = −120, 0, +120; Z = 100): the Ø20.5 motor boss hole, the 4 countersunk M3 holes around it (on a 26 mm circle), and the Ø2.5 hall-sensor wire hole 20 mm above. Also every other screw hole (battery tray, front beam, latch block, consoles, Pi, perfboard, skid strips), the 84 × 70 mm **pod exit** in the rear wall (bottom edge at Z = 125), and the 26 × 8 mm **air intake** low on the rear wall.
2. **Side walls stay exactly 3.0 mm thick at the motor faces** (a 40 mm circle around each boss hole, both sides). The motor shaft length is set by this.
3. **The inside of the box doesn't shrink.** Inner size 278 × 190 mm, floor top at Z = 83. Nothing new inside: the motors have only 2 mm to spare between them.
4. **The hatch must stay removable** from the top, flush, with its 4 thumb screws and finger notch, and the rear cover must stay unscrewable to reach the servo.
5. **Size limit.** The robot must fit a **300 × 300 × 300 mm** box with the legs folded. It's at **296.3 (long) × 297.0 (wide) × 232 (tall)** now. So:
   - **Front and rear:** at most **+1.5 mm** sticking out at each end.
   - **Sides:** at most **+2 mm** outward (the SHRAVAN letters already use 1.2 mm). The legs pass 12.5 mm from the wall, so nothing may stick out near the hips.
   - **Top:** up to about **+60 mm** of height is available, but keep the camera's view clear (it looks forward and 10–15° down) and don't put anything on the hatch that stops it coming off.
6. **The legs must stay fully visible.** We're in category ABR-II (flexible/compliant robots), and the bending C-legs are what the judges look at. **No fairings, covers or guards over or around the legs**, and nothing that would hide them in the video.
7. **Underside stays flat**, apart from the skid strips. The belly slides over rubble.
8. **Weight:** the robot is at about 5.1 kg and must stay under about 6 kg (leg strength). Keep extra material to **+150 g at most** in total.

## Printing rules (one Bambu H2S, black PETG only)

- **One colour: black.** No multi-colour; use relief (raised/engraved, at least **0.8 mm** deep) to make graphics show.
- Max part size about **320 × 320 × 320 mm**. The body tub (284 × 198 × 155) already fits in one piece.
- Overhangs **45° or steeper** need no support. Avoid big flat overhangs.
- Minimum wall **1.2 mm**, minimum embossed detail **1 mm wide**.
- Text: bold fonts (Arial Black-style) at **at least 8 mm tall**, or it turns to mush.

## Deadline

The video is due **Monday 14 Dec, 11:00 AM**, and the body is the longest print (~10 h). Unless your version is ready and checked **by Saturday 12 Dec evening**, we'll print the current v2 and your design can be used for a reprint before Bhavnagar (18–20 Dec).
