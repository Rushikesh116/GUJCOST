"""Run the rescue lane with RGB detections, driven hips and releasable free-body pods."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from disaster_lab import scene, element, numbers, cad
from walk_lab import simulate

OUT = Path(__file__).parent / 'results'
MARKERS = [(.68,.24), (1.53,-.24), (2.45,.24)]
POD_MASS = cad.POD_MASS_G/1000
W,H = 480,320

def build(seed, blind=False, level=2, markers=MARKERS):
    root=ET.fromstring(scene('debris' if level else 'flat',level,seed,True))
    world=root.find('worldbody')
    bot=world.find("body[@name='chassis']")
    parts=[p for p in cad.build_assembly(parked=False) if p.material not in ('leg','keepout')]
    for i,p in enumerate(parts):
        if p.material=='pod': bot.remove(bot.find(f"geom[@mesh='part{i}']"))
    # Remove the three nominal payload masses from the lumped body.
    inertia=bot.find('inertial')
    mass=float(inertia.get('mass'))
    inertia.set('mass',str(mass-3*POD_MASS))
    for geom in bot.iter('geom'):
        if geom.get('contype')!='0':
            geom.set('contype','2');geom.set('conaffinity','1')
    # Bits: terrain=1, robot=2, payload=4, magazine=8.
    for g in world.findall('geom'): g.set('conaffinity','7')
    element(bot,'camera',name='mast',pos='.144 0 .178',xyaxes='0 -1 0 .242 0 .970',fovy=75)
    eq=element(root,'equality')
    contacts=element(root,'contact')
    floor=world.find("geom[@type='plane']")
    floor.set('name','ground')
    mesh=cad.tumbler_pod()
    element(root.find('asset'),'mesh',name='discharge_pod',vertex=numbers(np.asarray(mesh.vertices).flatten()/1000),face=' '.join(str(i) for face in mesh.faces for i in face))
    for i,x in enumerate((-.069,0,.069)):
        z=.066+x*.16
        pod=element(world,'body',name=f'pod{i}',pos=numbers([x,0,.105+z]))
        element(pod,'freejoint',name=f'freepod{i}')
        element(pod,'inertial',mass=POD_MASS,pos='0 0 -.011',diaginertia='.00015 .00010 .00015')
        element(contacts,'pair',geom1='ground',geom2=f'payload{i}',condim=6,friction='.8 .8 .008 .012 .012')
        element(pod,'geom',type='mesh',mesh='discharge_pod',name=f'payload{i}',mass=POD_MASS,
                contype=4,conaffinity=13,rgba='.1 .82 .95 1',friction='.7 .004 .0005')
        element(eq,'weld',name=f'latch{i}',body1='chassis',body2=f'pod{i}',solref='.005 1')
    element(bot,'geom',name='tray',type='box',pos='-.016 0 .028',size='.148 .044 .003',
            euler='0 -.16 0',contype=8,conaffinity=4,mass=0,rgba='.38 .42 .45 1')
    for i,(x,y) in enumerate(markers):
        dummy=element(world,'body',name=f'dummy{i}',pos=numbers([x,y,0]))
        color='.38 .39 .4 1' if blind else '.95 .025 .82 1'
        element(dummy,'geom',type='capsule',fromto='0 0 .035 0 0 .125',size='.033',rgba=color)
        element(dummy,'geom',type='sphere',pos='0 0 .174',size='.024',rgba=color)
    return root

def observations(image,d,cam_id,fy):
    # Segment the competition placeholder colour, then back-project each blob's
    # centre ray to the approximate target centre height, using known camera pose.
    r,g,b=image.astype('int16').transpose(2,0,1)
    mask=(r>65)&(b>55)&(r>g*1.75)&(b>g*1.65)
    cols=np.flatnonzero(mask.sum(axis=0)>=3)
    blobs=[]
    for group in np.split(cols,np.flatnonzero(np.diff(cols)>2)+1):
        if len(group)<4: continue
        ys,xs=np.where(mask[:,group[0]:group[-1]+1])
        if ys.size<35 or ys.max()-ys.min()<9: continue
        u=float(xs.mean()+group[0]); v=float(ys.mean())
        # Known target height (.195 m); scale from apparent image height.
        depth=.195*fy/(1+ys.max()-ys.min())
        if not .12<depth<1.1: continue
        ray=np.array([(u-W/2)/fy,(H/2-v)/fy,-1])
        point=d.cam_xpos[cam_id]+d.cam_xmat[cam_id].reshape(3,3)@ray*depth
        blobs.append((point[:2],(int(group[0]),int(ys.min()),int(group[-1]),int(ys.max()))))
    return blobs

def arguments():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=31);p.add_argument('--video',action='store_true');p.add_argument('--blind',action='store_true');return p.parse_args()

def run(a, display=None, *, period=2., level=2, sequential=False):
    OUT.mkdir(exist_ok=True)
    rng=np.random.default_rng(a.seed+933)
    markers=[(x+rng.uniform(-.14,.14),rng.choice([-1,1])*rng.uniform(.22,.37)) for x,_ in MARKERS] if sequential else MARKERS
    drive=[1.,0.] if sequential else None
    target=None
    stopped_since=None
    travel_time=0.
    progress=0.
    last_x=0.
    xml=ET.tostring(build(a.seed,a.blind,level,markers),encoding='unicode')
    model=mj.MjModel.from_xml_string(xml)
    cam_id=model.camera('mast').id
    fy=H/(2*math.tan(math.radians(model.cam_fovy[cam_id]/2)))
    ext=mj.MjvCamera();ext.distance=1.28;ext.azimuth=110;ext.elevation=-25
    tracks=[]; drops=[];release_times=[];events=[]; name=f'rescue3d-{a.seed}'+('-blind' if a.blind else '')
    if sequential: name+=f'-buffered-{level}-{period:g}'
    path=OUT/(name+'.mp4')
    vid=None
    if a.video:
        vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W*2}x{H}','-r','10','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
    def log(time,kind,**kw): events.append(dict(time=round(time,2),event=kind,**kw))
    finalpods=[]; fired_at=None
    with mj.Renderer(model,height=H,width=W) as renderer:
        def observe(m,d,tilt,k):
            nonlocal fired_at,finalpods,target,stopped_since,travel_time,progress,last_x
            for i in range(len(drops)):
                body = m.body(f'pod{i}').id
                rotation = d.xmat[1].reshape(3,3)
                behind = (rotation.T @ (d.xpos[body]-d.xpos[1]))[0]
                relative_speed = (d.cvel[body,3:] - d.cvel[1,3:]) @ rotation[:,0]
                push = np.clip(7*(-.38-relative_speed),-2.2,2.2)
                d.xfrc_applied[body,:3] = push*rotation[:,0] if behind > -.195 and d.time-release_times[i]<1.5 else 0
            if k%50:return False
            renderer.update_scene(d,camera='mast');image=renderer.render().copy()
            if sequential and k:
                if drive[0]:
                    travel_time+=.1
                    progress+=float(d.xpos[1,0])-last_x
                last_x=float(d.xpos[1,0])
            for pos,(l,t,r,b) in observations(image,d,cam_id,fy):
                idx=next((j for j,tr in enumerate(tracks) if np.linalg.norm(pos-tr['xy'])<.34),None)
                if idx is None:
                    idx=len(tracks);tracks.append(dict(xy=pos.copy(),hits=0,last=-1,confirmed=False,dropped=False))
                track=tracks[idx]
                if track['last']==k or (sequential and track['confirmed']):continue
                if k-track['last']>100 and not track['confirmed']:track['hits']=0
                track.update(xy=.65*track['xy']+.35*pos,hits=track['hits']+1,last=k)
                if track['hits']>=3 and not track['confirmed'] and not sequential:
                    track['confirmed']=True
                    log(d.time,'camera confirmation',track=idx,xy=track['xy'].tolist())
                image[t:b+1,[l,r]]=[60,255,80];image[[t,b],l:r+1]=[60,255,80]
            if sequential and target is None:
                candidates=[j for j,tr in enumerate(tracks) if tr['hits']>=3 and not tr['confirmed'] and tr['xy'][0]>d.xpos[1,0]-.15]
                if candidates:
                    target=min(candidates,key=lambda j:np.linalg.norm(tracks[j]['xy']-d.xpos[1,:2]))
                    tracks[target]['confirmed']=True
                    log(d.time,'camera confirmation',track=target,xy=tracks[target]['xy'].tolist())
            for j,tr in enumerate(tracks):
                if not tr['confirmed'] or tr['dropped'] or len(drops)==3:continue
                delta=d.xmat[1].reshape(3,3).T@(np.r_[tr['xy'],d.xpos[1,2]]-d.xpos[1])
                ready = -.46<delta[0]<-.20 and abs(delta[1])<.42
                if sequential:
                    if target!=j:continue
                    # Aim for a pass beside the dummy so the rear outlet clears it.
                    side=np.sign(tr['xy'][1]-d.xpos[1,1])
                    wanted=tr['xy'][1]-.24*side
                    yaw=math.atan2(d.xmat[1,3],d.xmat[1,0])
                    drive[1]=float(np.clip((wanted-d.xpos[1,1])*.85-yaw*.8,-.24,.24))
                    if ready or drive[0]==0:
                        drive[:]=[0.,0.]
                        speed=np.linalg.norm(d.qvel[:3])
                        stopped_since=(d.time if stopped_since is None else stopped_since) if speed<.02 else None
                        ready=stopped_since is not None and d.time-stopped_since>=.4 and abs(delta[1])<.42
                if ready:
                    i=len(drops);d.eq_active[m.equality(f'latch{i}').id]=0
                    tr['dropped']=True;drops.append(j);release_times.append(d.time);fired_at=d.time
                    log(d.time,'release',track=j,pod=i,speed_m_s=round(float(np.linalg.norm(d.qvel[:3])),4))
            if sequential and target is not None and tracks[target]['dropped'] and d.time-fired_at>2:
                target=None;stopped_since=None;drive[:]=[1.,0.]
            if sequential and target is None:
                drive[1]=float(np.clip(-d.xpos[1,1]*.7-math.atan2(d.xmat[1,3],d.xmat[1,0])*.8,-.24,.24))
            finalpods=[d.body(f'pod{i}').xpos.copy() for i in range(len(drops))]
            if vid or display:
                ext.lookat[:]=d.xpos[1]+[.07,0,.02]; renderer.update_scene(d,camera=ext)
                panels=np.concatenate([renderer.render(),image],axis=1)
                if vid: vid.stdin.write(panels.tobytes())
                if display: display(panels,d.time,sum(tr['confirmed'] for tr in tracks),len(drops))
            return (len(drops)==3 and d.time-fired_at>3.5) or d.xpos[1,0]>3.4 or abs(d.xpos[1,1])>.6
        try:
            result=simulate('',0,period,.75,-.785,70,model=model,observe=observe,drive=drive)
        finally:
            if vid:vid.stdin.close(); assert vid.wait()==0
    # Ground truth is used here only, after the autonomous run.
    scored=set();distances=[]
    for i,pos in enumerate(finalpods):
        ds=[np.linalg.norm(pos[:2]-np.array(v)) for v in markers]
        j=int(np.argmin([np.linalg.norm(tracks[drops[i]]['xy']-v) for v in markers]));distances.append(round(float(ds[j]),3))
        if ds[j]<=.45 and pos[2]<.09:scored.add(j)
    report=dict(period=period,rubble_cm=level,markers=markers,walking_forward_m_s=round(progress/travel_time,4) if travel_time else None,seed=a.seed,blind=a.blind,motion=result,events=events,final_pods=[q.tolist() for q in finalpods],intended_distances_m=distances,unique_deliveries=len(scored))
    (OUT/(name+'.json')).write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)
    return report
if __name__=='__main__':run(arguments())
