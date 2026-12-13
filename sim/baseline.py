"""Simplified RHex baseline: rigid curved legs, not a validated robot model."""
import argparse, json, math
from pathlib import Path
import mujoco as mj
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--seconds', type=float, default=10)
p.add_argument('--period', type=float, default=1.3)
p.add_argument('--view', action='store_true')
a = p.parse_args()
legs=[]; motors=[]
for i,x in enumerate((-.12, 0, .12)):
    # Released Option B: 196 mm body, 10 mm coupling, 15 mm leg,
    # with the centre leg plane 20 mm farther out on each side.
    leg_y = .1155 + (.020 if i == 1 else 0)
    for j,y in enumerate((-leg_y,leg_y)):
        name=f'leg{i}{j}'
        segments=[]
        # Arc is a simplified rigid crescent, with hub at one end.
        pts=[(-.05*math.sin(t), 0, -.05+.05*math.cos(t)) for t in np.linspace(0, math.pi, 17)]
        for u,v in zip(pts,pts[1:]):
            dx, dz = v[0]-u[0], v[2]-u[2]
            angle = -math.atan2(dz, dx)
            mid = ((u[0]+v[0])/2, 0, (u[2]+v[2])/2)
            pos=' '.join(f'{z:.7f}' for z in mid)
            quat=f'{math.cos(angle/2):.8f} 0 {math.sin(angle/2):.8f} 0'
            segments.append(f'<geom type="box" pos="{pos}" quat="{quat}" size="{math.hypot(dx,dz)/2+.0002:.7f} .0075 .00165" mass=".006" rgba=".2 .55 .8 1"/>')
        legs.append(f'<body name="{name}" pos="{x} {y} 0"><joint name="{name}" type="hinge" axis="0 1 0" damping=".05"/>{"".join(segments)}</body>')
        motors.append(f'<motor name="{name}" joint="{name}" gear="1" ctrllimited="true" ctrlrange="-1.96 1.96"/>')
xml=f'''<mujoco model="shravan_baseline"><option timestep=".002" gravity="0 0 -9.81"/><worldbody><light pos="0 0 3"/><geom name="floor" type="plane" size="5 5 .1" rgba=".8 .8 .8 1" friction="1 .01 .001"/><body name="chassis" pos="0 0 .105"><freejoint/><geom type="box" pos="0 0 .0575" size=".142 .098 .0775" mass="4.337" rgba=".8 .4 .15 1"/>{''.join(legs)}</body></worldbody><actuator>{''.join(motors)}</actuator></mujoco>'''
model=mj.MjModel.from_xml_string(xml); data=mj.MjData(model)
viewer=None
if a.view:
    import mujoco.viewer
    viewer=mujoco.viewer.launch_passive(model,data)
start=None; max_tilt=0
for step in range(int(a.seconds/model.opt.timestep)):
    # Alternating tripod. Constant-speed gait is intentionally a simple baseline.
    t=data.time
    for i in range(6):
        row,col=divmod(i,2); phase=math.pi*((row+col)%2)
        target=2*math.pi*t/a.period+phase
        angle=data.qpos[7+i]; speed=data.qvel[6+i]
        error=math.atan2(math.sin(target-angle),math.cos(target-angle))
        data.ctrl[i]=np.clip(2.0*error + .1*(2*math.pi/a.period-speed),-1.96,1.96)
    mj.mj_step(model,data)
    if start is None: start=data.qpos[:3].copy()
    mat=data.xmat[1].reshape(3,3); max_tilt=max(max_tilt,math.degrees(math.acos(np.clip(mat[2,2],-1,1))))
    if viewer and step % 10 == 0:
        viewer.sync()
        import time; time.sleep(.02)
end=data.qpos[:3].copy()
result={'seconds':a.seconds,'period':a.period,'displacement_m':(end-start).tolist(),'max_tilt_deg':max_tilt,'final_hip_height_m':float(end[2]),'caveat':'Exploratory rigid-leg simulation, based on Option B CAD dimensions but not a CAD collision model; uncalibrated.'}
print(json.dumps(result,indent=2))
if viewer: viewer.close()
