"""Render a recorded-speed trial with the same physics and the visible CAD assembly."""
import argparse
import json
import subprocess

import mujoco as mj
from disaster_lab import KINDS, OUT, scene, trial

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--course',choices=KINDS,default='debris')
    parser.add_argument('--level',type=int,default=4)
    parser.add_argument('--seed',type=int,default=31)
    args = parser.parse_args()
    choice = json.loads((OUT/'champion.json').read_text())
    model = mj.MjModel.from_xml_string(scene(args.course,args.level,args.seed,visuals=True))
    camera = mj.MjvCamera()
    camera.distance, camera.azimuth, camera.elevation = 1.05, 112, -18
    path = OUT/f'{args.course}-{args.level}-{args.seed}.mp4'
    with mj.Renderer(model,height=360,width=640) as renderer:
        with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','20','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE) as encoder:
            def frame(m,d):
                camera.lookat[:] = [d.qpos[0]+.07,d.qpos[1],d.qpos[2]]
                renderer.update_scene(d,camera=camera)
                encoder.stdin.write(renderer.render().tobytes())
            result = trial(model,choice['selected'],frame)
            encoder.stdin.close()
            if encoder.wait(): raise RuntimeError('ffmpeg failed')
    print(path,result)
if __name__=='__main__': main()
