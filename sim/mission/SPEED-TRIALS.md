# Sequential rescue speed tests

The controller changes the left and right contact arcs to steer toward a camera-estimated service point alongside each target. This lets the rear outlet pass the dummy. It pauses the gait clock and holds the hip targets until the sampled chassis speed is below 0.02 m/s for at least 0.4 seconds (10 Hz observation), releases one pod, waits two seconds and selects the next camera track. Sighting memory preserves observations of other dummies made during the approach or stop. Candidate targets have to be seen in multiple RGB frames. Camera pose and target height are assumed known.

The course is a forward search lane with three victims, their lateral offsets and longitudinal positions drawn from the layout seed. The rough patch occupies the first section of the lane. Heights vary from 30% to 100% of the selected debris height. The same seed, terrain and victim placements are reused across speeds. The simulator checks a pod against its intended victim after the run, using a 0.45 m horizontal tolerance and the existing ground-height test. Motor behaviour, optics, leg stiffness and ejection remain approximate.

A pass requires three distinct scored deliveries, three stopped releases, no simulated fall and peak tilt at or below 30 degrees. This tilt threshold is an engineering screening choice. Walking speed is net forward displacement per second of commanded walking, excluding stops; it is not instantaneous speed or total mission-average speed. The entries labelled buffered in speed-comparison.csv correspond to the current controller. Other entries document earlier controllers.

Run from the project root:

```sh
sim/.venv/bin/python sim/mission/watch_physical.py --port 8097 --period 1.3 --level 4 --seed 31
sim/.venv/bin/python sim/mission/speed_trials.py --periods 1.3 --levels 4 --seeds 31 73 97 109 151 193 227 271 307
sim/.venv/bin/python sim/mission/speed_report.py
```
