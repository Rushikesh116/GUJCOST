"""Matched-layout evaluation of the camera-guided stop-and-serve gait."""
import argparse
import csv
import json
from physical import run, OUT

p=argparse.ArgumentParser()
p.add_argument('--periods',type=float,nargs='+',default=[2,1.7,1.4,1.2,1,.85])
p.add_argument('--levels',type=int,nargs='+',default=[4,6])
p.add_argument('--seeds',type=int,nargs='+',default=[31,73,97])
p.add_argument('--video',action='store_true')
args=p.parse_args()
for period in args.periods:
    for level in args.levels:
        for seed in args.seeds:
            r=run(argparse.Namespace(seed=seed,blind=False,video=args.video),period=period,level=level,sequential=True)
            print('TRIAL',period,level,seed,r['walking_forward_m_s'],r['unique_deliveries'],r['motion']['max_tilt_deg'],flush=True)
