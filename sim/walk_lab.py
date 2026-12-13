"""Repeatable, exploratory RHex gait search. Not a validated hardware model."""
import argparse, csv, itertools, json, math, time
from pathlib import Path
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parent
DT = .002
# Illustrative output-shaft model, not a measured motor curve.
NO_LOAD_SPEED = 100 * 2 * math.pi / 60
ASSUMED_STALL_TORQUE = 2.45  # N m (25 kg cm); do not treat as a verified stall rating
BRAKE_LIMIT = 1.96

def terrain(kind, seed):
    if kind == 'flat': return ''
    if kind in ('slope', 'slope6', 'slope10'):
        # Nominal ramp angle; geometry and contact remain approximations.
        a=math.radians({'slope':8,'slope6':6,'slope10':10}[kind]); length=1.5
        cx=.32+length/2; cz=length/2*math.tan(a)-.025
        end_x=cx+length/2*math.cos(a)+.025*math.sin(a)
        end_z=cz+length/2*math.sin(a)+.025*math.cos(a)
        return (f'<geom name="ramp" type="box" pos="{cx} 0 {cz}" euler="0 {-a} 0" size="{length/2} .8 .025" rgba=".55 .52 .45 1" friction="1 .01 .001"/>'
                f'<geom name="landing" type="box" pos="{end_x+2} 0 {end_z-.025}" size="2 .8 .025" rgba=".55 .52 .45 1" friction="1 .01 .001"/>')
    rng=np.random.default_rng(seed); obstacles=[]
    for row in range(9):
        for col in range(-3,4):
            x=.43+row*.16+rng.uniform(-.015,.015)
            y=col*.115+rng.uniform(-.012,.012)
            h=rng.uniform(.008,.025) if kind=='rubble_low' else rng.uniform(.015,.045)
            obstacles.append(f'<geom type="box" pos="{x:.5f} {y:.5f} {h/2:.5f}" size=".068 .05 {h/2:.5f}" rgba=".55 .4 .25 1" friction="1 .01 .001"/>')
    return ''.join(obstacles)

def model_for(kind, seed):
    legs=[]; actuators=[]
    for row,x in enumerate((-.12,0,.12)):
        yoffset=.1155+(.020 if row==1 else 0)
        for col,y in enumerate((-yoffset,yoffset)):
            name=f'leg{row}{col}'
            points=[(-.05*math.sin(t), 0, -.05+.05*math.cos(t)) for t in np.linspace(0,math.pi,17)]
            segments=[]
            for u,v in zip(points,points[1:]):
                dx,dz=v[0]-u[0],v[2]-u[2]; angle=-math.atan2(dz,dx)
                pos=' '.join(f'{z:.7f}' for z in ((u[0]+v[0])/2,0,(u[2]+v[2])/2))
                quat=f'{math.cos(angle/2):.8f} 0 {math.sin(angle/2):.8f} 0'
                segments.append(f'<geom type="box" pos="{pos}" quat="{quat}" size="{math.hypot(dx,dz)/2+.0002:.7f} .0075 .00165" mass=".006" rgba=".1 .65 .65 1"/>')
            legs.append(f'<body name="{name}" pos="{x} {y} 0"><joint name="{name}" type="hinge" axis="0 1 0" damping=".05"/>{"".join(segments)}</body>')
            actuators.append(f'<motor joint="{name}" ctrllimited="true" ctrlrange="-1.96 1.96"/>')
    xml=f'''<mujoco model="SHRAVAN simplified"><compiler angle="radian"/><option timestep="{DT}" gravity="0 0 -9.81"/><worldbody><light pos="0 0 3"/><geom type="plane" size="5 5 .1" rgba=".8 .8 .8 1" friction="1 .01 .001"/>{terrain(kind,seed)}<body name="chassis" pos="0 0 .105"><freejoint/><inertial pos=".0091 0 .04185" mass="4.337" diaginertia=".02257 .03782 .04304"/><geom name="chassis_shell" type="box" pos="0 0 .0575" size=".142 .098 .0775" mass="0" rgba=".3 .35 .4 1"/>{''.join(legs)}</body></worldbody><actuator>{''.join(actuators)}</actuator></mujoco>'''
    return mj.MjModel.from_xml_string(xml)

def simulate(kind, seed, period, stance, offset, seconds=8, viewer=False, trace_path=None, *, model=None, observe=None, posture=None, drive=None):
    if model is None:
        model = model_for(kind, seed)
    d = mj.MjData(model)
    hip_joints = model.actuator_trnid[:, 0]
    angles = model.jnt_qposadr[hip_joints]
    speeds = model.jnt_dofadr[hip_joints]
    # Initialize legs with alternating tripod phase, avoiding a large initial command.
    phases=np.array([math.pi*((i//2+i%2)%2) for i in range(6)])
    for i in range(6):
        phase=phases[i]/(2*math.pi)
        d.qpos[angles[i]] = offset + (math.pi/2 * phase/stance if phase < stance else math.pi/2 + 3*math.pi/2 * (phase-stance)/(1-stance))
    mj.mj_forward(model,d)
    v=None
    if viewer:
        import mujoco.viewer
        v=mujoco.viewer.launch_passive(model,d)
    samples=[]; max_snapshot=None
    max_tilt=0.; sum_tilt=0.; max_power=0.; max_joint_speed=0.; fall=False; start=d.qpos[:3].copy(); n=0
    gait_time = 0.0
    for k in range(int(seconds/DT)):
        left_offset = right_offset = offset
        if posture is not None:
            rotation = d.xmat[1].reshape(3, 3)
            pitch = math.asin(float(np.clip(rotation[2, 0], -1, 1)))
            yaw = math.atan2(rotation[1, 0], rotation[0, 0])
            lean = np.clip(posture[0] * pitch, -.35, .35)
            steer = np.clip(posture[1] * yaw, -.25, .25)
            left_offset, right_offset = offset + lean + steer, offset + lean - steer
        for i in range(6):
            phase=((gait_time if drive is not None else d.time)/period+phases[i]/(2*math.pi))%1
            # Slow contact arc (90 degrees) followed by faster recovery.
            contact_arc=math.pi/2
            if drive is not None:
                contact_arc *= 1 + drive[1] * (1 if i%2==0 else -1)
            if phase<stance:
                goal=offset+contact_arc*(phase/stance); vel=contact_arc/(period*stance)
            else:
                goal=offset+contact_arc+(2*math.pi-contact_arc)*(phase-stance)/(1-stance)
                vel=(2*math.pi-contact_arc)/(period*(1-stance))
            goal += (left_offset if i%2 else right_offset) - offset
            error=math.atan2(math.sin(goal-d.qpos[angles[i]]),math.cos(goal-d.qpos[angles[i]]))
            # Linear drive envelope: torque drops towards zero at assumed no-load
            # speed in the direction of travel. Opposing torque is braking; this
            # simplified envelope omits current, voltage, thermal and gearbox losses.
            vel=min(vel, NO_LOAD_SPEED)
            if drive is not None: vel *= drive[0]
            requested=1.2*error+.08*(vel-d.qvel[speeds[i]])
            omega=d.qvel[speeds[i]]
            drive_limit=ASSUMED_STALL_TORQUE*max(0., 1-abs(omega)/NO_LOAD_SPEED)
            limit=drive_limit if requested*omega >= 0 else BRAKE_LIMIT
            d.ctrl[i]=np.clip(requested,-limit,limit)
        if drive is not None: gait_time += DT * drive[0]
        mj.mj_step(model,d)
        mat=d.xmat[1].reshape(3,3)
        tilt=math.degrees(math.acos(float(np.clip(mat[2,2],-1,1))))
        if trace_path and (k % 50 == 0 or tilt > max_tilt):
            contacts=[]
            for c in d.contact[:d.ncon]:
                names=[]
                for geom_id in (c.geom1,c.geom2):
                    geom_name=mj.mj_id2name(model,mj.mjtObj.mjOBJ_GEOM,geom_id)
                    body_name=mj.mj_id2name(model,mj.mjtObj.mjOBJ_BODY,int(model.geom_bodyid[geom_id]))
                    names.append(geom_name or body_name or 'world')
                contacts.append(names)
            snap={'time_s':round(float(d.time),3),'position_m':[round(float(x),4) for x in d.qpos[:3]],'tilt_deg':round(tilt,2),'contacts':contacts}
            if k % 50 == 0: samples.append(snap)
            if tilt > max_tilt: max_snapshot=snap
        max_tilt=max(max_tilt,tilt); sum_tilt+=tilt; n+=1
        max_power=max(max_power,float(np.max(np.abs(d.ctrl*d.qvel[speeds]))))
        max_joint_speed=max(max_joint_speed,float(np.max(np.abs(d.qvel[speeds]))))
        if tilt>60 or d.qpos[2]<.025 or not np.isfinite(d.qpos).all(): fall=True; break
        if observe and observe(model, d, tilt, k): break
        if v and k%10==0:
            if not v.is_running(): break
            v.sync(); time.sleep(.02)
    if v: v.close()
    if trace_path:
        trace_path.parent.mkdir(parents=True,exist_ok=True)
        trace_path.write_text(json.dumps({'surface':kind,'period':period,'stance':stance,'offset':offset,'samples':samples,'peak_tilt':max_snapshot},indent=2)+'\n')
    x,y,z=(d.qpos[:3]-start).tolist()
    # Score forward progress; penalise side drift and early falls.
    score=x-abs(y)*.5-(1.0 if fall else 0)-max(0,max_tilt-15)*.025
    return dict(surface=kind,seed=seed,period=period,stance=stance,offset=offset,elapsed=round(float(d.time),3),forward_m=round(x,4),side_m=round(y,4),max_tilt_deg=round(max_tilt,2),mean_tilt_deg=round(sum_tilt/n,2),max_motor_mechanical_w=round(max_power,2),max_joint_rpm=round(max_joint_speed*60/(2*math.pi),1),fell=fall,score=round(score,4))

def main():
    p=argparse.ArgumentParser(); p.add_argument('--view',action='store_true'); p.add_argument('--surface',choices=['flat','slope','slope6','slope10','rubble_low','rubble_high'],default='flat'); p.add_argument('--seed',type=int,default=31); p.add_argument('--period',type=float,default=1.8); p.add_argument('--stance',type=float,default=.55); p.add_argument('--offset',type=float,default=-.785); p.add_argument('--seconds',type=float,default=8); p.add_argument('--search',action='store_true'); p.add_argument('--trace', type=Path); args=p.parse_args()
    if not args.search:
        print(json.dumps(simulate(args.surface,args.seed,args.period,args.stance,args.offset,args.seconds,args.view,args.trace),indent=2)); return
    candidates=[]
    # Training surfaces/seeds are separate from the held-out evaluation.
    for period,stance,offset in itertools.product([1.5,2.0,2.5],[.35,.5,.65],[-2.35,-.785,.785,2.35]):
        runs=[simulate(s,seed,period,stance,offset,8) for s,seed in [('flat',11),('slope',11),('rubble_low',11),('rubble_low',17)]]
        candidates.append({'period':period,'stance':stance,'offset':offset,'training_score':round(float(np.mean([r['score'] for r in runs])),4),'training_falls':sum(r['fell'] for r in runs)})
    candidates.sort(key=lambda r:(r['training_falls'], -r['training_score']))
    best=candidates[0]
    evaluation=[simulate(s,seed,best['period'],best['stance'],best['offset'],8) for s,seed in [('flat',31),('slope',31),('slope6',31),('slope10',31),('rubble_low',31),('rubble_low',73),('rubble_high',31),('rubble_high',73)]]
    report={'model_warning':'Simplified rigid legs and assumed linear torque-speed envelope; mass, torque, friction and braking are uncalibrated. No claim about real robot performance. Positive x is forward.','selection':'Minimize falls, then maximize mean score on flat/8-degree slope and low-rubble seeds 11/17; 6/10-degree ramps, high rubble and seeds 31/73 held out. Flat and 8-degree slope are shared geometries.','winner':best,'top_candidates':candidates[:5],'held_out':evaluation}
    out=ROOT/'results'; out.mkdir(exist_ok=True)
    (out/'gait_search.json').write_text(json.dumps(report,indent=2)+'\n')
    with (out/'gait_candidates.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=candidates[0].keys()); w.writeheader(); w.writerows(candidates)
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
