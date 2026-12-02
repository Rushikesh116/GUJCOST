# CAD follow-up 2: three small clashes before printing

The option B rerun looks right: 292 mm wide, 5 mm motor gap, 4.92 kg, folded pose stable. Three things the checks didn't catch (I confirmed each one with bounding-box overlaps in your own `build_assembly`):

1. **Encoder cable keep-outs collide.**
   - The middle motors' upward keep-out goes 2.3 mm into `pod_0`.
   - The front motors' keep-out goes 14 mm into the battery.
   - Fix: point the encoder cables **horizontally along ±x**, into the free space between hips (x 17–103 on each side is empty at motor height). Move the keep-out boxes to match and add keep-out-vs-everything to the check.
2. **The second battery only exists in the mass list** (at (105, 0, 160)). Placed there it would overlap the front pod (pod reaches x = 97, battery starts at x = 88).
   - Fix: stack it directly on battery 1 at x = 120, z 142–166. That gives 6 mm to the front pod and ~2.5 mm to the front wall. Model it as geometry and recheck.
   - Also note battery 1 sits 1 mm above the front motors (117 → 118). Add a 3 mm tray/foam so it can't rub.
3. **The Pi 5 cooler is 0.5 mm under the roof** (top 232.0, roof underside 232.5). The fan will starve. Cut a vented opening in the roof above the Pi (about 60 × 50) or leave that roof section open.

After these, print the side-wall test slice once the calipers measurement of the Rhino is in. No need to resend everything: just `cad_report.md` and the side render.
