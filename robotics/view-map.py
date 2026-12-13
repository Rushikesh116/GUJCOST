"""Make a self-contained, rotatable browser view from a sparse PLY map."""
import json
import math
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
lines = (root / "map.ply").read_text().splitlines()
points = []
for line in lines[lines.index("end_header") + 1:]:
    p = [float(x) for x in line.split()[:3]]
    if len(p) == 3 and all(math.isfinite(x) for x in p):
        points.append(p)
if not points:
    raise SystemExit("Map is empty; no 3D viewer generated. Try a better camera sequence.")
template = r'''<!doctype html><meta charset="utf-8"><title>SHRAVAN sparse 3D map</title>
<style>body{margin:0;background:#101820;color:#e4edf2;font:15px system-ui}header{padding:20px 28px}h1{font-size:24px;margin:0 0 8px}p{margin:4px 0;color:#aabac5}canvas{width:100vw;height:calc(100vh - 125px);display:block;touch-action:none}</style>
<header><h1>SHRAVAN · Sparse 3D map</h1><p id="count"></p><p>Drag to rotate · Scroll to zoom · Monocular scale is arbitrary; distances are not metres.</p></header><canvas></canvas>
<script>
const points=__POINTS__,canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d');
document.querySelector('#count').textContent=points.length.toLocaleString()+' landmarks · '+__LABEL__;
let yaw=.2,pitch=-.15,zoom=1,last=null;
const sorted=[0,1,2].map(k=>points.map(p=>p[k]).sort((a,b)=>a-b));
const center=sorted.map(a=>a[Math.floor(a.length/2)]);
const extent=Math.max(...sorted.map(a=>a[Math.floor(a.length*.95)]-a[Math.floor(a.length*.05)]),.01);
function draw(){const d=devicePixelRatio||1,w=canvas.clientWidth,h=canvas.clientHeight;canvas.width=w*d;canvas.height=h*d;ctx.scale(d,d);ctx.fillStyle='#101820';ctx.fillRect(0,0,w,h);
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),s=Math.min(w,h)*.7*zoom/extent;
 const projected=points.map(p=>{let x=p[0]-center[0],y=p[1]-center[1],z=p[2]-center[2],a=cy*x+sy*z,b=-sy*x+cy*z;return[a,cp*y-sp*b,sp*y+cp*b]}).sort((a,b)=>b[2]-a[2]);
 ctx.fillStyle='#61e7b2';for(const p of projected){ctx.globalAlpha=Math.max(.2,Math.min(1,.65-p[2]/extent*.3));ctx.fillRect(w/2+p[0]*s,h/2+p[1]*s,2,2)}ctx.globalAlpha=1;}
canvas.onpointerdown=e=>{last=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove=e=>{if(!last)return;yaw+=(e.clientX-last[0])*.008;pitch+=(e.clientY-last[1])*.008;last=[e.clientX,e.clientY];draw()};
canvas.onpointerup=canvas.onpointercancel=()=>last=null;
canvas.onwheel=e=>{e.preventDefault();zoom=Math.max(.1,Math.min(20,zoom*Math.exp(-e.deltaY*.001)));draw()};
window.onresize=draw;draw();</script>'''
label = "Synthetic software test" if "demo-" in root.name else "Camera reconstruction"
html = template.replace("__POINTS__", json.dumps(points, separators=(",", ":"))).replace("__LABEL__", json.dumps(label))
(root / "map.html").write_text(html)
print(f"3D viewer: {root / 'map.html'}")
