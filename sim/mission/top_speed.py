"""Measure sustained forward speed over a timed window with the full payload."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from xml.etree import ElementTree as ET
import csv
import math

from physical import build, mj, simulate, OUT


def trial(case):
    level, period, stance, seed = case
    model = mj.MjModel.from_xml_string(ET.tostring(build(seed, level=level, markers=()), encoding='unicode'))
    samples = []
    lane_exit = False
    drive = [1., 0.]
    def observe(m, d, tilt, step):
        nonlocal lane_exit
        x, y = d.qpos[:2]
        yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
        drive[1] = max(-.24, min(.24, -.7*y-.8*yaw))
        if step % 50 == 0:
            samples.append((d.time, x))
        lane_exit = abs(y) > .36
        return lane_exit
    result = simulate('', seed, period, stance, -.785, 8, model=model, observe=observe, drive=drive)
    first = next((x for t, x in samples if t >= 2), None)
    t, x = samples[-1]
    speed = (x-first)/(t-2) if first is not None and t>2.1 else 0
    if level:
        entry = next((t for t, x in samples if x >= .36), None)
        exit_time = next((t for t, x in samples if x >= 1.20), None)
        speed = .84/(exit_time-entry) if entry is not None and exit_time is not None else 0
    passed = speed > 0 and not lane_exit and not result['fell'] and result['max_tilt_deg'] <= 30
    return [level, period, stance, seed, round(speed,4), passed, result['max_tilt_deg'], result['max_joint_rpm']]


if __name__ == '__main__':
    cases = product((0,4,6),(.65,.75,.85,.95,1.05,1.15,1.25,1.35,1.5,1.7,2),(.55,.65,.75),(31,73,97))
    with ProcessPoolExecutor(5) as pool:
        rows=list(pool.map(trial,cases))
    with (OUT/'top-speed.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['rubble_cm','period_s','stance','seed','speed_m_s','passed','tilt_deg','peak_joint_rpm'])
        w.writerows(rows)
    for level in (0,4,6):
        groups={}
        for r in rows:
            if r[0]==level: groups.setdefault(tuple(r[1:3]),[]).append(r)
        valid=[(min(r[4] for r in v),k,v) for k,v in groups.items() if all(r[5] for r in v)]
        print(level,sorted(valid,reverse=True)[:2])
