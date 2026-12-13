"""Serve a real-time, locally rendered MuJoCo rescue mission."""
import argparse
import json
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from physical import run

PAGE = b'''<!doctype html><meta name="viewport" content="width=device-width"><title>SHRAVAN live rescue</title>
<style>body{font:16px system-ui;background:#152329;color:#eff5f3;max-width:1100px;margin:4vh auto;padding:14px}h1{font-size:1.6rem}section{display:flex;justify-content:space-around;margin:.6em 0}img{display:block;width:100%;aspect-ratio:3/1;background:#23343a}button{padding:.5em 1em;font:inherit}p{min-height:1.5em}</style>
<h1>SHRAVAN &middot; live rescue simulation</h1><section><b>Outside view</b><b>Onboard RGB camera</b></section><img id="view" alt="Waiting for the simulation"><p id="status">Starting physics...</p><button id="again">Run again</button>
<script>const statusLine=document.querySelector('#status'),img=document.querySelector('#view');async function start(){await fetch('/start',{method:'POST'})}
async function tick(){try{let r=await fetch('/frame',{cache:'no-store'});statusLine.textContent=r.headers.get('X-Status');if(r.status===200){let u=URL.createObjectURL(await r.blob()),prev=img.src;img.src=u;if(prev.startsWith('blob:'))URL.revokeObjectURL(prev)}}finally{setTimeout(tick,100)}}
document.querySelector('#again').onclick=start;start().then(tick);</script>'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--period',type=float,default=1.5)
    parser.add_argument('--level',type=int,default=4)
    parser.add_argument('--seed',type=int,default=31)
    parser.add_argument('--port',type=int,default=8096)
    args=parser.parse_args()
    lock=threading.Lock()
    trigger=threading.Event()
    state={'image':b'', 'status':'Ready', 'busy':False}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            if self.path=='/':
                body=PAGE; mime='text/html'; status='Ready'
            elif self.path=='/frame':
                with lock: body=state['image']; status=state['status']
                mime='image/bmp'
            else: self.send_error(404);return
            self.send_response(200 if body else 204);self.send_header('Content-Type',mime)
            self.send_header('Cache-Control','no-store');self.send_header('X-Status',status)
            self.send_header('Content-Length',str(len(body)));self.end_headers()
            if body:self.wfile.write(body)
        def do_POST(self):
            if self.path!='/start': self.send_error(404);return
            with lock:
                if not state['busy']:
                    state.update(busy=True,status='Starting',image=b'');trigger.set()
            self.send_response(204);self.end_headers()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    print(f'Live viewer http://127.0.0.1:{args.port}/',flush=True)
    while True:
        trigger.wait();trigger.clear()
        began=time.monotonic()
        def display(rgb,t,identified,released):
            time.sleep(max(0,began+t-time.monotonic()))
            h,w,_=rgb.shape
            pixels=rgb[::-1,:,::-1].tobytes()
            bmp=struct.pack('<2sIHHI',b'BM',54+len(pixels),0,0,54)+struct.pack('<IiiHHIIiiII',40,w,h,1,24,0,len(pixels),0,0,0,0)+pixels
            with lock:state.update(image=bmp,status=f'{t:.1f} s   |   Camera confirmations {identified}   |   Pods released {released}')
        try:
            report=run(argparse.Namespace(seed=args.seed,video=False,blind=False),display,period=args.period,level=args.level,sequential=True)
            msg=f"Finished in {report['motion']['elapsed']:.1f} s   |   Verified deliveries {report['unique_deliveries']} of 3"
        except Exception as error:
            msg=f'Simulation error: {error}';print(msg,flush=True)
        with lock:state.update(status=msg,busy=False)
if __name__=='__main__':main()
