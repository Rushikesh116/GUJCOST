"""2D rescue mission simulator with idealised sensors and kinematic motion.

Distances are metres; this mission-level test does not simulate legs or camera pixels.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import argparse
import heapq
import json
import math
import random

SIZE = 4.0
CELL = .10
N = round(SIZE / CELL)
ROBOT_RADIUS = .16
DELIVERY_RANGE = .45
SPEED = .12
START = (.3, .3)

@dataclass
class Config:
    seed: int = 31
    obstacles: int = 8
    victims: int = 3
    packs: int = 3
    victim_mode: str = 'color'
    max_seconds: float = 300


def distance(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])


def make_arena(config):
    rng = random.Random(config.seed)
    obstacles = []
    for _ in range(config.obstacles):
        for attempt in range(100):
            p = (rng.uniform(.65, 3.45), rng.uniform(.65, 3.45))
            radius = rng.uniform(.10, .22)
            if distance(p, START) > .65 and all(distance(p, q[:2]) > radius+q[2]+.12 for q in obstacles):
                obstacles.append((*p, radius)); break
    victims = []
    for _ in range(config.victims):
        for attempt in range(200):
            p = (rng.uniform(.55, 3.45), rng.uniform(.55, 3.45))
            if (distance(p, START) > .6 and all(distance(p, o[:2]) > o[2]+ROBOT_RADIUS+.15 for o in obstacles)
                and all(distance(p, v) > .85 for v in victims)):
                victims.append(p); break
        else:
            raise RuntimeError('Could not place requested victims')
    return obstacles, victims


def blocked(cell, obstacles):
    x, y = ((cell[0]+.5)*CELL, (cell[1]+.5)*CELL)
    if min(x, y, SIZE-x, SIZE-y) < ROBOT_RADIUS:
        return True
    return any(distance((x,y), o[:2]) <= o[2]+ROBOT_RADIUS for o in obstacles)


def pathfind(start, goal, obstacles):
    start = (int(start[0]/CELL), int(start[1]/CELL))
    goal = (int(goal[0]/CELL), int(goal[1]/CELL))
    if blocked(start,obstacles) or blocked(goal,obstacles): return None
    queue = [(0, start)]
    previous = {start: None}
    cost = {start: 0}
    while queue:
        _, node = heapq.heappop(queue)
        if node == goal:
            path = []
            while node is not None:
                path.append(((node[0]+.5)*CELL,(node[1]+.5)*CELL)); node = previous[node]
            return path[::-1]
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            n=(node[0]+dx,node[1]+dy)
            if not (0<=n[0]<N and 0<=n[1]<N) or blocked(n,obstacles): continue
            if dx and dy and (blocked((node[0]+dx,node[1]),obstacles) or blocked((node[0],node[1]+dy),obstacles)): continue
            new=cost[node]+math.hypot(dx,dy)
            if new < cost.get(n,math.inf):
                cost[n]=new; previous[n]=node
                heapq.heappush(queue,(new+math.dist(n,goal),n))
    return None


def visible(a,b,obstacles):
    steps=max(1,math.ceil(distance(a,b)/.03))
    return not any(distance((a[0]+(b[0]-a[0])*i/steps,a[1]+(b[1]-a[1])*i/steps),o[:2]) < o[2] for o in obstacles for i in range(1,steps))


def run(config):
    obstacles,victims=make_arena(config)
    # Ideal sensor abstraction: omnidirectional, 0.8 m, clear line of sight.
    # Perfect pose and previously known obstacle positions are assumed.
    waypoints=[((x+.5)*CELL,(y+.5)*CELL) for y in range(4,N-3,6) for x in (range(4,N-3,6) if (y//6)%2 else range(N-4,3,-6))]
    waypoints=[p for p in waypoints if not blocked((int(p[0]/CELL),int(p[1]/CELL)),obstacles)]
    position=START; t=0.; packs=config.packs; identified=set(); delivered=set(); events=[]; route=[START]
    timeline=[{'time_s':0., 'position':START, 'state':'Searching'}]
    def event(kind, **values): events.append({'time_s':round(t,2),'event':kind,**values})
    def travel(goal):
        nonlocal position,t
        path=pathfind(position,goal,obstacles)
        if path is None: return False
        for point in path:
            duration=distance(position,point)/SPEED
            if duration > 0:
                timeline.append({'time_s':t, 'position':position, 'state':'Moving'})
            if t+duration>config.max_seconds:
                fraction=(config.max_seconds-t)/duration
                position=(position[0]+fraction*(point[0]-position[0]),position[1]+fraction*(point[1]-position[1]))
                t=config.max_seconds
                route.append(position)
                timeline.append({'time_s':t, 'position':position, 'state':'Time limit'})
                return False
            t+=duration
            position=point; route.append(point)
            timeline.append({'time_s':t, 'position':position, 'state':'Moving'})
        return True
    event('start')
    for waypoint in waypoints:
        if t>=config.max_seconds or len(delivered)==len(victims): break
        if not travel(waypoint): continue
        # Observations occur at search waypoints. IDs and positions are simulated ground truth.
        for i,victim in enumerate(victims):
            if i in identified or distance(position,victim)>.8 or not visible(position,victim,obstacles): continue
            if t+2>config.max_seconds: t=config.max_seconds; break
            timeline.append({'time_s':t, 'position':position, 'state':'Confirming victim'})
            identified.add(i); t+=2; event('identified',victim=i,mode=config.victim_mode)
            timeline.append({'time_s':t, 'position':position, 'state':'Victim identified'})
            if packs<=0: continue
            choices=[]
            for x in range(N):
                for y in range(N):
                    p=((x+.5)*CELL,(y+.5)*CELL)
                    if .20<=distance(p,victim)<=DELIVERY_RANGE and not blocked((x,y),obstacles) and visible(p,victim,obstacles):
                        choices.append(p)
            choices.sort(key=lambda p:distance(position,p))
            for target in choices:
                if travel(target):
                    if t+3>config.max_seconds: t=config.max_seconds; break
                    timeline.append({'time_s':t, 'position':position, 'state':'Delivering pack'})
                    t+=3; packs-=1; delivered.add(i)
                    event('delivered',victim=i,robot_position=position)
                    timeline.append({'time_s':t, 'position':position, 'state':'Pack delivered'})
                    break
                if t>=config.max_seconds: break
    complete=len(delivered)==len(victims) and t<=config.max_seconds
    event('finish',complete=complete)
    timeline.append({'time_s':t, 'position':position, 'state':'Mission complete' if complete else 'Mission ended'})
    return {'config':asdict(config),'assumptions':['perfect localization and known static obstacle map','ideal 360-degree color/heat detection within 0.8 m at search waypoints','perfect victim identity and delivery confirmation','kinematic 0.12 m/s movement and ideal turns','delivery succeeds within 0.45 m; no physical pod simulation','all arena dimensions and victim locations are synthetic'],
            'obstacles':obstacles,'victims':victims,'route':route,'events':events,'timeline':timeline,
            'result':{'identified':len(identified),'delivered':len(delivered),'elapsed_s':round(t,2),'complete':complete,'theoretical_task_points':20*len(identified)+30*len(delivered)+(20 if complete and t<300 else 0),'note':'Raw task points only; 100-point matrix conversion and qualifying score require organiser clarification.'}}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--seed',type=int,default=31);p.add_argument('--victims',type=int,default=3);p.add_argument('--packs',type=int,default=3);p.add_argument('--mode',choices=['color','heat'],default='color');p.add_argument('--output',type=Path,default=Path(__file__).parent/'results'/'mission.json'); a=p.parse_args()
    r=run(Config(seed=a.seed,victims=a.victims,packs=a.packs,victim_mode=a.mode));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r['result'],indent=2))
if __name__=='__main__': main()
