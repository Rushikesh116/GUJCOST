"""Create a standalone animated mission playback page."""
import argparse
import json
from pathlib import Path
from rescue import Config, run

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--seed', type=int, default=31)
parser.add_argument('--mode', choices=('color', 'heat'), default='color')
args = parser.parse_args()
mission = run(Config(seed=args.seed, victim_mode=args.mode))
out = ROOT / 'results'
out.mkdir(exist_ok=True)
(out / 'mission.json').write_text(json.dumps(mission, indent=2) + '\n')
page = (ROOT / 'viewer.html').read_text().replace('__MISSION_DATA__', json.dumps(mission).replace('</', '<\\/'))
(out / 'viewer.html').write_text(page)
print(json.dumps(mission['result'], indent=2))
print(out / 'viewer.html')
