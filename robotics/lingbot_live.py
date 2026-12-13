"""Bounded, low-frame-rate live-camera reconstruction on Apple Silicon."""
import argparse
import json
import subprocess
from pathlib import Path
import threading
import time
import traceback

import cv2
import numpy as np
import mlx.core as mx
import viser
import viser.transforms as transforms
ROOT = Path(__file__).resolve().parent


class SSHCamera:
    """Read the Pi's camera-compressed JPEG frames through an SSH pipe."""
    def __init__(self, host, device):
        import shlex
        remote = ('ffmpeg -hide_banner -loglevel error -f v4l2 '
                  '-input_format mjpeg -video_size 1280x720 -framerate 5 '
                  f'-i {shlex.quote(device)} -c:v copy -f image2pipe -')
        self.process = subprocess.Popen(
            ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', host, remote],
            stdout=subprocess.PIPE, bufsize=0)
        self.buffer = b''

    def isOpened(self):
        return self.process.poll() is None

    def set(self, *_):
        pass

    def read(self):
        while True:
            start = self.buffer.find(b'\xff\xd8')
            end = self.buffer.find(b'\xff\xd9', max(0, start + 2))
            if start >= 0 and end >= 0:
                data = self.buffer[start:end + 2]
                self.buffer = self.buffer[end + 2:]
                frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
                if frame is not None:
                    return True, frame
            chunk = self.process.stdout.read(65536)
            if not chunk:
                return False, None
            self.buffer += chunk
            if len(self.buffer) > 8 * 1024 * 1024:
                raise RuntimeError('Invalid or oversized camera stream')

    def release(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--ssh-camera", help="SSH destination for a Pi USB camera")
    parser.add_argument("--camera-device", default="/dev/video0")
    parser.add_argument("--weights", type=Path, default=ROOT / "lingbot-checkpoints/lingbot-map-fp16.safetensors")
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--wait-for-weights", action="store_true", help="Keep preview open while checkpoint downloads")
    parser.add_argument("--auto-start", action="store_true", help="Start automatically after the model loads")
    parser.add_argument("--max-frames", type=int, default=20)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / time.strftime("lingbot-live-%Y%m%d-%H%M%S"))
    args = parser.parse_args()
    if not 4 <= args.max_frames <= 20:
        parser.error("For this first 16 GB test, max-frames must be between 4 and 20")
    if not args.weights.exists() and not args.wait_for_weights:
        parser.error(f"Checkpoint download is not complete: {args.weights}")
    capture = SSHCamera(args.ssh_camera, args.camera_device) if args.ssh_camera else cv2.VideoCapture(args.camera, cv2.CAP_AVFOUNDATION)
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    if not capture.isOpened():
        raise RuntimeError("Camera unavailable. Enable Camera permission for Codex/Terminal in macOS Settings, or select another camera index.")
    server = viser.ViserServer(host="127.0.0.1", port=args.port)
    server.gui.add_markdown("## LingBot MLX · Live camera\nLow-frame-rate dense point cloud. Move slowly through a static scene. Learned scale is unverified.\n\nPress SPACE in the camera window to begin. Q stops capture; close this server with Ctrl+C.")
    status = server.gui.add_text("Status", initial_value="Waiting for SPACE", disabled=True)
    server.scene.set_up_direction("-y")
    server.scene.add_grid("/grid", plane="xz", cell_size=.1, section_size=1.)
    latest_lock = threading.Lock()
    latest = [None]
    start = threading.Event()
    ready = threading.Event()
    stop = threading.Event()
    done = threading.Event()
    error = []
    stored = {key: [] for key in ("points", "colors", "confidence", "poses", "intrinsics")}
    durations = []
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "frames").mkdir(exist_ok=True)

    def read_latest():
        with latest_lock:
            return None if latest[0] is None else latest[0].copy()

    def publish(pred, rgb_images):
        from lingbot_common import geometry
        points, confidence, poses, intrinsics = geometry(pred, rgb_images)
        for xyz, rgb, conf, pose, intrinsic in zip(points, rgb_images, confidence, poses, intrinsics):
            index = len(stored["points"])
            for key, value in zip(stored, (xyz, rgb, conf, pose, intrinsic)):
                stored[key].append(value)
            cv2.imwrite(str(args.output / "frames" / f"{index:04d}.jpg"), cv2.cvtColor((rgb*255).astype(np.uint8), cv2.COLOR_RGB2BGR))
            mask = np.isfinite(xyz).all(axis=-1) & (conf > 1.5)
            mask[1::2, :] = False
            mask[:, 1::2] = False
            server.scene.add_point_cloud(f"/frames/{index}/points", points=xyz[mask],
                colors=(np.clip(rgb[mask], 0, 1)*255).astype(np.uint8), point_size=.003)
            server.scene.add_camera_frustum(f"/frames/{index}/camera", fov=float(2*np.arctan(rgb.shape[0]/(2*intrinsic[1,1]))),
                aspect=rgb.shape[1]/rgb.shape[0], scale=.025, image=(rgb*255).astype(np.uint8),
                wxyz=transforms.SO3.from_matrix(pose[:3,:3]).wxyz, position=pose[:3,3])
            if index == 0:
                @server.on_client_connect
                def connect(client):
                    client.camera.position = pose[:3,3] + np.array([0., -.15, -.6])
                    client.camera.look_at = pose[:3,3] + pose[:3,2] * .5
            status.value = f"Mapped {index+1}/{args.max_frames} frames — move slowly"

    def worker():
        try:
            # MLX streams are thread-local; the camera preview runs on the main
            # thread while inference runs here.
            mx.set_default_stream(mx.new_stream(mx.gpu))
            # Import model modules on this thread as well: some modules create
            # MLX arrays at import time and must use the same GPU stream.
            from lingbot_common import load_model, preprocess, save_result
            while not args.weights.exists():
                status.value = "Model downloading — camera preview only for now"
                if stop.wait(.5): return
            status.value = "Loading MLX model — camera preview stays active"
            model = load_model(args.weights)
            ready.set()
            status.value = "Ready — press SPACE in camera preview"
            if args.auto_start:
                status.value = "Starting scan in 3 seconds — move slowly"
                if stop.wait(3): return
                start.set()
            while not start.wait(.1):
                if stop.is_set(): return
            initial = []
            status.value = "Collecting 4 initial views — move sideways slowly"
            for _ in range(4):
                if stop.is_set(): return
                image = read_latest()
                if image is None: raise RuntimeError("No camera image")
                initial.append(preprocess(image))
                time.sleep(.6)
            model.clean_kv_cache()
            before = time.monotonic()
            rgb = np.stack(initial)
            pred = model(mx.array(rgb[None], dtype=mx.float16), num_frame_for_scale=4, num_frame_per_block=4, causal_inference=True)
            mx.eval(pred)
            durations.append(time.monotonic()-before)
            publish(pred, rgb)
            while len(stored["points"]) < args.max_frames and not stop.is_set():
                rgb = preprocess(read_latest())[None]
                before = time.monotonic()
                pred = model(mx.array(rgb[None], dtype=mx.float16), num_frame_for_scale=4, num_frame_per_block=1, causal_inference=True)
                mx.eval(pred)
                durations.append(time.monotonic()-before)
                publish(pred, rgb)
                print(status.value, f"last inference {durations[-1]:.2f}s", flush=True)
            arrays = {key: np.asarray(value) for key, value in stored.items()}
            stats = {"source": "live camera", "frames": len(stored["points"]), "inference_seconds": sum(durations),
                     "peak_mlx_memory_bytes": mx.get_peak_memory(), "scale_validated": False,
                     "finite_fraction": float(np.isfinite(arrays["points"]).mean()),
                     "confidence_above_1_5": float((arrays["confidence"] > 1.5).mean())}
            save_result(args.output, **arrays, stats=stats)
            status.value = f"Scan saved: {stats['frames']} frames. Drag in 3D view to explore."
            model.clean_kv_cache()
            mx.clear_cache()
        except Exception as exc:
            error.append(str(exc))
            traceback.print_exc()
            status.value = f"Error: {exc}"
        finally:
            done.set()

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    print(f"LIVE VIEWER READY: http://127.0.0.1:{args.port}\nPress SPACE in the camera window to begin mapping. Move the camera; keep the scene mostly static.", flush=True)
    try:
        while not done.is_set():
            ok, frame = capture.read()
            if not ok: raise RuntimeError("Camera stopped delivering images")
            with latest_lock: latest[0] = frame
            text = "Model downloading/loading | Q: stop" if not ready.is_set() else "SPACE: start scan | Q: stop" if not start.is_set() else f"Mapped {len(stored['points'])}/{args.max_frames} | move VERY slowly | Q: stop"
            cv2.putText(frame, text, (15, 35), cv2.FONT_HERSHEY_SIMPLEX, .65, (20, 240, 20), 2)
            cv2.imshow("LingBot live camera — SPACE to start", frame)
            key = cv2.waitKey(1) & 255
            if key == 32 and ready.is_set(): start.set()
            elif key in (ord('q'), 27): stop.set(); break
    finally:
        capture.release()
        cv2.destroyAllWindows()
    if start.is_set(): thread.join()
    if error: raise RuntimeError(error[0])
    print(f"Camera released. Viewer remains at http://127.0.0.1:{args.port}. Ctrl+C closes it.", flush=True)
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt: pass


if __name__ == "__main__":
    main()
