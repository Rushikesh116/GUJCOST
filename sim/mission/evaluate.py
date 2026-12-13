"""Evaluate the mission planner on reproducible synthetic layouts."""
from collections import Counter
from pathlib import Path
import csv
import json
from rescue import Config, run, SIZE

out = Path(__file__).parent / 'results'
out.mkdir(exist_ok=True)
rows=[]
for mode in ('color','heat'):
    for seed in range(20):
        result=run(Config(seed=seed,victim_mode=mode))
        rows.append({'mode':mode,'seed':seed,**result['result']})
with (out/'evaluation.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
example=run(Config(seed=31))
(out/'mission.json').write_text(json.dumps(example,indent=2)+'\n')
# The plot shows assumed ground truth, which is available to the planner in this prototype.
scale=160
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="700" viewBox="0 0 720 700"><rect width="720" height="700" fill="#f5f6f8"/><text x="40" y="25" font-family="sans-serif" font-size="18">Synthetic rescue mission — seed 31</text><g transform="translate(40 40)"><rect width="640" height="640" fill="white" stroke="#333"/>']
for x,y,r in example['obstacles']:
    parts.append(f'<circle cx="{x*scale}" cy="{(SIZE-y)*scale}" r="{r*scale}" fill="#82715b"/>')
for i,(x,y) in enumerate(example['victims']):
    parts.append(f'<circle cx="{x*scale}" cy="{(SIZE-y)*scale}" r="9" fill="#d33"/><text x="{x*scale+12}" y="{(SIZE-y)*scale}" font-family="sans-serif" font-size="14">V{i+1}</text>')
points=' '.join(f'{x*scale:.1f},{(SIZE-y)*scale:.1f}' for x,y in example['route'])
parts.append(f'<polyline points="{points}" fill="none" stroke="#056ba8" stroke-width="2"/><circle cx="48" cy="592" r="6" fill="#19964b"/></g></svg>')
(out/'mission.svg').write_text(''.join(parts))
print('Results', {mode: {'complete':sum(r['complete'] for r in rows if r['mode']==mode),'runs':20,'mean_delivered':round(sum(r['delivered'] for r in rows if r['mode']==mode)/20,2)} for mode in ('color','heat')})
print('Example',example['result'])
