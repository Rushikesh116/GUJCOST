# SHRAVAN walking lab

## Articulated CAD model and disaster courses

Open `results/disaster/shravan.xml` in MuJoCo to inspect the assembled Option B robot. The exported scene contains the component meshes. Each C-leg has its own motor and a passive spring hinge halfway around its tapered arc. The collision model uses segmented leg contacts and a box for the chassis. The model uses 35 g per leg. In the toe-down pose its total mass is 4.9132 kg and its centre of gravity relative to the hip plane is (8.03, 0, 31.08) mm. These are CAD estimates. The model uses assumed stiffness (12–24 N m/rad), contact friction (0.60–1.05), motor characteristics and chassis inertia. Fixed rubble tiles model hard obstacles. The experiment does not cover shifting rubble, soil, water or structural damage.

The current gait lives in `results/disaster/champion.json`. To challenge it, run the following from the project root, replacing the three arguments with a proposed cycle period in seconds, fraction of the cycle allotted to the contact arc, and hip offset in radians. Run one challenge at a time.

```bash
sim/.venv/bin/python sim/challenge_gait.py 2.1 0.70 -0.80
```

Each proposal and the incumbent walk the same courses with fresh paired seeds. The program saves both sets of results. It promotes a candidate only when each terrain family has at least as many finishes and at most as many falls, and at least one count improves. This is an empirical comparison over sampled conditions. It gives no guarantee about future terrain. Different trials vary obstacle placement, friction and stiffness. Body-angle feedback was also tested using ideal orientation; physical sensor noise and latency still require calibration.

Run `sim/.venv/bin/python sim/capability_sweep.py` to reproduce the difficulty sweep. Run `sim/.venv/bin/python sim/replay_disaster.py --course debris --level 6 --seed 137` to render a trial with ffmpeg and local graphics. The robot starts walking on a short approach. A finish requires the chassis centre to reach x = 1.46 m within 35 seconds, inside a ±0.36 m centre corridor. Those bounds include a 24 cm allowance for the body around the test section. Tilt over 60° or hip height below 25 mm counts as a fall. Timeout can mean slow progress or a stall. Limits depend on these definitions. Debris levels specify the upper bound on generated tile heights. Inclines use degrees, and ledges and trench widths use centimetres. Trench depth is fixed at 25 cm.

The experiment history is in `results/disaster/`. The earlier constant-speed and rigid-leg experiments below use a different model.

## Earlier rigid-leg experiments

This is an exploratory MuJoCo simulation, not a validated model of the physical robot. It uses the released Option B CAD dimensions: 196 mm body width, 15 mm legs, 120 mm hip pitch, and the middle legs offset outwards by 20 mm. Legs are rigid segmented C arcs. Mass distribution, ground contact, flexible legs, motors, power supply and terrain are approximations. Do not send these gait parameters directly to real motors without a separate controlled hardware test.

Run the search from the project root:

```bash
sim/.venv/bin/python sim/walk_lab.py --search
```

The search compares 36 programmed alternating-tripod gaits on flat ground, an 8-degree ramp, and two seeded low-rubble courses, then evaluates the selected gait on different rubble seeds, a taller-rubble condition and 6- and 10-degree ramps. It is parameter search, not reinforcement learning. A simulated fall is defined as body tilt above 60 degrees or hip height under 25 mm. The score rewards forward movement and penalizes sideways drift, large tilt and falling; this is not a safety or performance certification. Flat ground and ramp geometries are shared between selection and evaluation, not independent tests. The grid of boxes only represents one approximate type of rubble. Reports are in `sim/results/`.

To view a course interactively on macOS, run in Terminal:

```bash
sim/.venv/bin/mjpython sim/walk_lab.py --view --surface rubble_high --period 1.5 --stance .65 --offset -.785
```

Other surface names: `flat`, `slope` (8 degrees), `slope6`, `slope10`, `rubble_low`. Add `--seed 73` for another terrain layout. Viewer operation has not been confirmed: an earlier viewer launch from the agent environment exited unexpectedly. Use Ctrl+C to stop.

The model has an illustrative linear output torque-speed envelope based on assumed 100 rpm no-load speed and 2.45 N m stall torque; these are not measured or verified stall ratings. Braking, current limits, losses and heat are simplified or omitted. Contact can drive joints above no-load speed. Reported power is simulated shaft mechanical power, not electrical power, and must not be used for motor selection. The manually selected 2-second, 0.75-stance gait in `results/slope_gait_comparison.json` was chosen after inspecting 10-degree test results, so that course is not a held-out validation. The initial poses are simplified; tune the gait, validate physics and add sensors and a realistic terrain model before considering RL or transferring anything to hardware.

## Slope diagnosis (model revision)

The chassis inertial centre was moved toward the CAD report's estimated parked-assembly centre of gravity (8.03 mm forward, 131.08 mm high); the simplified 4.337 kg chassis inertial position also compensates approximately for the six separate 0.096 kg legs. It is not an exact CAD mass-property import, and moving legs change total centre of mass. The ramp now has a long flat landing; the old ramp dropped directly to the floor at its top. Results generated before this revision (`gait_search.json`, `gait_candidates.csv`, `slope_gait_comparison.json` and `cad_com_long_tests.json`) use an older model and must not be compared directly or treated as current. Current ramp tests: `results/slope_landing_tests.json`.

For a diagnostic contact trace:

```bash
sim/.venv/bin/python sim/walk_lab.py --surface slope --period 2 --stance .75 --offset -.785 --seconds 35 --trace sim/results/new_slope_trace.json
```

Trace sampling is every 0.1 s plus a peak-tilt contact snapshot. A course is not proven complete merely because the centre passes its end: check the full robot clears the obstacle, stays within the course boundaries, and remains stable afterwards. Ramps are idealised and their start/end transitions have not been validated against a real arena.
