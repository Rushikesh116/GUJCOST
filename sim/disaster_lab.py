"""CAD-based SHRAVAN locomotion trials. Units are metres, kilograms and radians."""
import csv
import json
import math
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
from walk_lab import simulate, DT

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import shravan_cad as cad

OUT = ROOT / 'results' / 'disaster'
ROUTE_END = 1.22
BODY_MARGIN = .24  # approximate chassis-centre clearance allowance
FINISH = ROUTE_END + BODY_MARGIN
LANE = .60
KINDS = ('incline', 'debris', 'ledge', 'trench')
LEVELS = {'incline': (6, 10, 14, 18), 'debris': (2, 4, 6, 8),
          'ledge': (2, 4, 6, 8), 'trench': (4, 8, 12, 16)}

def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items()})

def numbers(values):
    return ' '.join(f'{v:.9g}' for v in values)

def scene(kind, level, seed, visuals=False):
    rng = np.random.default_rng(seed)
    friction = rng.uniform(.60, 1.05)
    root = ET.Element('mujoco', model='SHRAVAN Option B')
    element(root, 'compiler', angle='radian')
    element(root, 'option', timestep=DT, integrator='implicitfast')
    asset = element(root, 'asset')
    world = element(root, 'worldbody')
    element(world, 'light', pos='0 -1 3', directional='true')
    def slab(x, y, z, hx, hy, hz, pitch=0):
        element(world, 'geom', type='box', pos=numbers((x,y,z)), size=numbers((hx,hy,hz)),
                euler=numbers((0,-pitch,0)), priority=1, friction=f'{friction} .01 .001',
                rgba='.52 .42 .31 1')
    start = .32 + rng.uniform(-.035,.035)
    # Set the trench floor 25 cm below the crossing; other courses start at grade.
    floor_z = -.25 if kind == 'trench' else 0
    element(world, 'geom', type='plane', pos=f'0 0 {floor_z}', size='5 3 .1',
            priority=1, friction=f'{friction} .01 .001', rgba='.65 .70 .70 1')
    if kind == 'incline':
        a = math.radians(level)
        length = (ROUTE_END-start)/math.cos(a)
        height = length*math.sin(a)
        slab((start+ROUTE_END)/2+.02*math.sin(a), 0, height/2-.02*math.cos(a),
             length/2, LANE, .02, a)
        slab(ROUTE_END+1,0,height-.025,1,LANE,.025)
    elif kind == 'trench':
        far = start + level/100
        slab(start-1,0,-.125,1,LANE,.125)
        slab(far+1.5,0,-.125,1.5,LANE,.125)
    elif kind == 'ledge':
        slab(start+1.5,0,level/200,1.5,LANE,level/200)
    elif kind == 'debris':
        for x in np.linspace(start+.065,ROUTE_END-.065,6):
            for y in np.linspace(-.525,.525,8):
                h = rng.uniform(.3,1)*level/100
                slab(x+rng.uniform(-.008,.008),y,h/2,.062,.067,h/2)
    chassis = element(world,'body',name='chassis',pos='0 0 .105')
    element(chassis,'freejoint')
    leg_mass = cad.LEG_MASS_G/1000
    mass = cad.mass_cg_check(cad.SELECTED)
    total = mass['realistic_mass_model_g']/1000
    chassis_mass = total-6*leg_mass
    # Remove limb moments from the toe-down assembly CG before assigning chassis inertia.
    arc = cad.c_leg(width=cad.SELECTED.leg_w, hip=(0,0,0))
    slices = np.array(arc.vertices).reshape(-1,4,3)/1000
    mids = (slices[:-1].mean(axis=1)+slices[1:].mean(axis=1))/2
    whole_cg = (np.array(mass['cg_xyz_mm'])-[0,0,cad.HIP_Z])/1000
    chassis_cg = (total*whole_cg-6*leg_mass*mids.mean(axis=0))/chassis_mass
    dims = np.array([cad.BODY_L,cad.SELECTED.body_w,cad.BODY_H])/1000
    inertia = [chassis_mass*(dims[(i+1)%3]**2+dims[(i+2)%3]**2)/12 for i in range(3)]
    element(chassis,'inertial',mass=chassis_mass,pos=numbers(chassis_cg),diaginertia=numbers(inertia))
    element(chassis,'geom',type='box',pos='0 0 .0575',size=numbers(dims/2),mass=0,
            rgba='.35 .45 .5 '+('0' if visuals else '1'))
    if visuals:
        for part in cad.build_assembly(parked=False):
            if part.material in ('leg','keepout'): continue
            verts = (np.array(part.vertices)-[0,0,cad.HIP_Z])/1000
            name = 'part'+str(len(asset))
            element(asset,'mesh',name=name,vertex=numbers(verts.flatten()),face=' '.join(str(i) for f in part.faces for i in f))
            color = cad.COLORS.get(part.material,'#888888').lstrip('#')
            rgb = [int(color[i:i+2],16)/255 for i in (0,2,4)]
            element(chassis,'geom',type='mesh',mesh=name,contype=0,conaffinity=0,mass=0,rgba=numbers(rgb+[1]))
    actuators = element(root,'actuator')
    stiffness = rng.uniform(12,24)  # illustrative hinge stiffness, N m/rad
    for row,x in enumerate(cad.HIP_X):
        yabs = cad.SELECTED.middle_leg_center_y if row==1 else cad.SELECTED.front_leg_center_y
        for side in (-1,1):
            name = f'hip{row}_{side}'
            limb = element(chassis,'body',pos=numbers(np.array([x,side*yabs,0])/1000))
            element(limb,'joint',name=name,axis='0 1 0',damping='.05')
            origin = np.zeros(3)
            for k in range(0,48,3):
                if k == 24:
                    origin = slices[k].mean(axis=0)
                    limb = element(limb,'body',pos=numbers(origin))
                    element(limb,'joint',axis='0 1 0',stiffness=stiffness,damping='.035',
                            armature='.00015',limited='true',range='-.20 .20')
                a,b = slices[k].mean(axis=0),slices[k+3].mean(axis=0)
                delta=b-a
                half_thickness=np.linalg.norm(slices[k,1]-slices[k,0])/2
                element(limb,'geom',type='box',pos=numbers((a+b)/2-origin),
                        euler=numbers((0,-math.atan2(delta[2],delta[0]),0)),
                        size=numbers((np.linalg.norm(delta)/2+.0001,cad.SELECTED.leg_w/2000,half_thickness)),
                        mass=leg_mass/16,rgba='.08 .52 .49 1')
            element(actuators,'motor',joint=name,ctrllimited='true',ctrlrange='-1.96 1.96')
    return ET.tostring(root,encoding='unicode')

def trial(model, gait, movie=None):
    status='timeout'
    max_side=0.
    def observe(m,d,tilt,k):
        nonlocal status,max_side
        x,y = d.qpos[:2]
        max_side=max(max_side,abs(y))
        if movie and k%25==0: movie(m,d)
        if abs(y)+BODY_MARGIN > LANE: status='left lane'
        elif x >= FINISH: status='finished'
        return status!='timeout'
    result=simulate('',0,*gait[:3],35,model=model,observe=observe,posture=gait[3:] or None)
    return dict(outcome='fell' if result['fell'] else status,x=result['forward_m'],
                peak_tilt=result['max_tilt_deg'],max_side=round(max_side,4),seconds=result['elapsed'])

def rank(rows):
    return (sum(r['outcome']=='finished' for r in rows),
            -sum(r['outcome']=='fell' for r in rows),
            round(sum(min(r['x'],FINISH) for r in rows),2),
            -round(sum(r['peak_tilt'] for r in rows),1))

def sweep():
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    baseline=(2,.75,-.785)
    courses=[(k,LEVELS[k][1],s) for k in KINDS for s in (11,17)]
    models={c:mj.MjModel.from_xml_string(scene(*c)) for c in courses}
    def run(gait,cases,stage):
        batch=[]
        for kind,level,seed in cases:
            model=models.get((kind,level,seed))
            if model is None: model=mj.MjModel.from_xml_string(scene(kind,level,seed))
            r=dict(stage=stage,kind=kind,level=level,seed=seed,period=gait[0],stance=gait[1],offset=gait[2],**trial(model,gait))
            batch.append(r)
        rows.extend(batch)
        return batch
    best=baseline
    best_rank=rank(run(best,courses,'tune'))
    history=[(best,best_rank)]
    for gait in [(1.5,.65,-.785),(1.8,.7,-.785),(2.2,.72,-.95),(2,.65,-1.05),(1.8,.65,-.55),(2.4,.65,-.785)]:
        score=rank(run(gait,courses,'tune'))
        if score>best_rank:
            best,best_rank=gait,score
            history.append((best,best_rank))
    cases=[(k,l,s) for k in KINDS for l in LEVELS[k] for s in (31,73,97)]
    for gait in dict.fromkeys([baseline,best]): run(gait,cases,'evaluation')
    with (OUT/'trials.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('Tuning history',history,flush=True)
    for gait in dict.fromkeys([baseline,best]):
        tests=[r for r in rows if r['stage']=='evaluation' and (r['period'],r['stance'],r['offset'])==gait]
        print(gait,rank(tests),[(k,[sum(r['outcome']=='finished' for r in tests if r['kind']==k and r['level']==l) for l in LEVELS[k]]) for k in KINDS])
    (OUT/'selection.json').write_text(json.dumps({'baseline':baseline,'selected':best,'tuning_history':history},indent=2))
    (OUT/'shravan.xml').write_text(scene('debris',4,31,True))

if __name__=='__main__': sweep()
