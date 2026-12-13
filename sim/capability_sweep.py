"""Measure the retained controller after selection on fresh terrain and parameter draws."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from disaster_lab import OUT, scene, trial, mj

LEVELS = {'incline': (4,6,8,10,12,14,18),
          'debris': (2,4,6,8,10,12,15,18),
          'ledge': (2,3,4,5,6,7,8,10,12,16),
          'trench': (4,6,8,10,12,14,16)}
SEEDS = (211,251,283,317,353)

def run(args):
    kind,level,seed,gait=args
    m=mj.MjModel.from_xml_string(scene(kind,level,seed))
    return dict(kind=kind,level=level,seed=seed,**trial(m,gait))

def main():
    gait=json.loads((OUT/'champion.json').read_text())['selected']
    cases=[(kind,level,seed,gait) for kind,levels in LEVELS.items() for level in levels for seed in SEEDS]
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(run,cases))
    with (OUT/'capability.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    for k,levels in LEVELS.items():
        for level in levels:
            tests=[r for r in rows if r['kind']==k and r['level']==level]
            print(k,level,dict(Counter(r['outcome'] for r in tests)),max(r['peak_tilt'] for r in tests))
if __name__=='__main__': main()
