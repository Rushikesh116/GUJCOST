"""Summarise every stop-and-deliver run, including failures."""
import csv
import json
from pathlib import Path
from statistics import median

out=Path(__file__).parent/'results'
groups={}
for version in ('stop','sequential','buffered'):
    for path in sorted(out.glob(f'rescue3d-*-{version}-*.json')):
        data=json.loads(path.read_text())
        releases=[e for e in data['events'] if e['event']=='release']
        passed=(data['unique_deliveries']==3 and len(releases)==3
                and all(e['speed_m_s']<.02 for e in releases)
                and data['motion']['max_tilt_deg']<=30 and not data['motion']['fell'])
        key=version,data['rubble_cm'],data['period']
        groups.setdefault(key,[]).append((data,passed))
with (out/'speed-comparison.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['controller','rubble_cm','cycle_s','seeds','passes','trials','median_forward_walking_m_s','max_tilt_deg'])
    for key,runs in sorted(groups.items()):
        writer.writerow([*key,' '.join(str(d['seed']) for d,_ in runs),sum(p for _,p in runs),len(runs),
                         round(median(d['walking_forward_m_s'] for d,_ in runs),3),
                         max(d['motion']['max_tilt_deg'] for d,_ in runs)])
